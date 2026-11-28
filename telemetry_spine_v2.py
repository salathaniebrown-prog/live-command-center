#!/usr/bin/env python3
import json
import os
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.expanduser("~/live-command-center")
POLICY_FILE = os.path.join(BASE_DIR, "mutator_policy.json")
MUTATIONS_LOG = os.path.join(BASE_DIR, "watchdog_mutations.jsonl")
SPINE_LOG = os.path.join(BASE_DIR, "telemetry_spine.jsonl")
PORT = 8088

LATEST_STATE = {
    "watchdog_mutator": {},
    "starlink_context": {},
    "ingest_count": 0,
    "last_ingest_at": None
}

def read_json_file(path, fallback):
    if not os.path.exists(path):
        return fallback
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception as e:
        return {"error": str(e), **fallback}

def tail_jsonl(path, limit=50):
    if not os.path.exists(path):
        return []
    records = deque(maxlen=max(1, min(limit, 500)))
    try:
        with open(path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except Exception:
                    records.append({"raw": line})
    except Exception as e:
        return [{"error": str(e)}]
    return list(records)[::-1]

def read_meminfo_summary():
    info = {}
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
        total = round(info.get("MemTotal", 0) / 1024.0, 2)
        avail = round(info.get("MemAvailable", 0) / 1024.0, 2)
        used_pct = round(((total - avail) / total) * 100.0, 1) if total else 0.0
        return {"total_mib": total, "avail_mib": avail, "used_pct": used_pct, "swap": "NOSWAP"}
    except Exception as e:
        return {"error": str(e)}

class TelemetrySpineHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress noisy per-request stdout spam to preserve RAM/disk
        return

    def _send_json(self, code, payload):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(204, {})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path in ("/health", "/api/health"):
            policy = read_json_file(POLICY_FILE, {"version": 0})
            return self._send_json(200, {
                "ok": True,
                "service": "telemetry_spine_v2",
                "port": PORT,
                "policy_version": policy.get("version", 0),
                "ram": read_meminfo_summary(),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        if path in ("/api/telemetry", "/api/telemetry/spine"):
            policy = read_json_file(POLICY_FILE, {})
            recent_mutations = tail_jsonl(MUTATIONS_LOG, limit=15)
            return self._send_json(200, {
                "ok": True,
                "port": PORT,
                "ram": read_meminfo_summary(),
                "mutator_policy": policy,
                "recent_mutations": recent_mutations,
                "live_streams": LATEST_STATE,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        if path == "/api/watchdog/policy":
            policy = read_json_file(POLICY_FILE, {})
            return self._send_json(200, {
                "ok": True,
                "source": "mutator_policy.json",
                "policy": policy,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        if path == "/api/watchdog/mutations":
            limit = int(qs.get("limit", ["50"])[0])
            events = tail_jsonl(MUTATIONS_LOG, limit=limit)
            return self._send_json(200, {
                "ok": True,
                "source": "watchdog_mutations.jsonl",
                "count": len(events),
                "mutations": events,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        return self._send_json(404, {"ok": False, "error": f"Unknown route: {path}"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8", errors="ignore") if length > 0 else "{}"

        try:
            body = json.loads(raw)
        except Exception as e:
            return self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})

        # Hot-mutate mutator_policy.json thresholds live via API
        if path == "/api/watchdog/policy":
            policy = read_json_file(POLICY_FILE, {})
            allowed_keys = {"poll_interval_sec", "ram_warn_pct", "ram_critical_pct", "disk_warn_pct", "max_jsonl_bytes"}
            updated = []
            for k, v in body.items():
                if k in allowed_keys:
                    policy[k] = v
                    updated.append(k)
            if updated:
                policy["version"] = int(policy.get("version", 1)) + 1
                tmp = POLICY_FILE + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(policy, f, indent=2)
                os.replace(tmp, POLICY_FILE)
            return self._send_json(200, {"ok": True, "updated": updated, "policy": policy})

        # Ingest live telemetry packets from watchdog_mutator.py & starlink_spine_bridge.py
        if path in ("/api/telemetry", "/api/telemetry/spine", "/api/logs"):
            domain = body.get("domain", "general")
            LATEST_STATE["ingest_count"] += 1
            LATEST_STATE["last_ingest_at"] = datetime.now(timezone.utc).isoformat()
            if domain in ("watchdog_mutator", "starlink_context"):
                LATEST_STATE[domain] = body
            with open(SPINE_LOG, "a") as sf:
                sf.write(json.dumps({
                    "received_at": LATEST_STATE["last_ingest_at"],
                    "domain": domain,
                    "payload": body
                }) + "\n")
            return self._send_json(202, {
                "ok": True,
                "accepted": True,
                "domain": domain,
                "ingest_count": LATEST_STATE["ingest_count"]
            })

        return self._send_json(404, {"ok": False, "error": f"Unknown POST route: {path}"})

if __name__ == "__main__":
    os.chdir(BASE_DIR)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), TelemetrySpineHandler)
    print(f"[TELEMETRY-SPINE-V2] Listening on 0.0.0.0:{PORT} | Wired: mutator_policy.json + watchdog_mutations.jsonl")
    server.serve_forever()
