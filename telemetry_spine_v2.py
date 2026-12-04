#!/usr/bin/env python3
import json
import os
import sqlite3
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.expanduser("~/live-command-center")
POLICY_FILE = os.path.join(BASE_DIR, "mutator_policy.json")
MUTATIONS_LOG = os.path.join(BASE_DIR, "watchdog_mutations.jsonl")
SPINE_LOG = os.path.join(BASE_DIR, "telemetry_spine.jsonl")
STARLINK_DB = os.path.join(BASE_DIR, "starlink_satellite_spine.db")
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

def query_starlink_history(limit=50, norad_filter=None):
    if not os.path.exists(STARLINK_DB):
        return {"ok": True, "count": 0, "summary": {}, "frames": []}
    n = max(1, min(int(limit), 500))
    uri = f"file:{STARLINK_DB}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=2.0)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        if norad_filter:
            cur.execute(
                "SELECT * FROM satellite_frames WHERE norad_id = ? ORDER BY id DESC LIMIT ?",
                (str(norad_filter), n)
            )
        else:
            cur.execute("SELECT * FROM satellite_frames ORDER BY id DESC LIMIT ?", (n,))
        rows = [dict(r) for r in cur.fetchall()]

        cur.execute("""
            SELECT
                COUNT(*) AS total_frames,
                ROUND(AVG(downlink_mbps), 1) AS avg_downlink_mbps,
                ROUND(AVG(uplink_mbps), 1) AS avg_uplink_mbps,
                ROUND(AVG(rtt_ms), 2) AS avg_rtt_ms,
                ROUND(AVG(elevation_deg), 2) AS avg_elevation_deg,
                ROUND(MAX(isl_throughput_gbps), 1) AS peak_isl_gbps
            FROM satellite_frames
        """)
        summary_row = cur.fetchone()
        summary = dict(summary_row) if summary_row else {}
        conn.close()
        return {"ok": True, "count": len(rows), "summary": summary, "frames": rows}
    except Exception as e:
        return {"ok": False, "error": str(e), "frames": []}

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

        if path == "/api/starlink/history":
            limit = qs.get("limit", ["50"])[0]
            norad = qs.get("norad_id", [None])[0]
            data = query_starlink_history(limit=limit, norad_filter=norad)
            return self._send_json(200 if data.get("ok") else 500, {
                **data,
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
    print(f"[TELEMETRY-SPINE-V2] Listening on 0.0.0.0:{PORT} | Wired: /api/starlink/history + Watchdog Policy")
    server.serve_forever()
