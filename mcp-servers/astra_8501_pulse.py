#!/usr/bin/env python3
import hashlib, http.server, json, os, socketserver, threading, time

VAULT_DIR = os.path.expanduser("~/projects/GIT-BASH/.json_vault")
os.makedirs(VAULT_DIR, exist_ok=True)
SNAP_FILE = os.path.join(VAULT_DIR, "core_8501_snapshot.json")

STATE = {
    "port": 8501,
    "status": "NOMINAL_ACTIVE",
    "agents": 25000000,
    "burst_count": 0,
    "ram_pct": 0.0,
    "sha256": ""
}

def read_ram_pct():
    try:
        m = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                m[k.strip()] = int(v.strip().split()[0])
        tot = m.get("MemTotal", 1)
        avail = m.get("MemAvailable", 0)
        return round(((tot - avail) / tot) * 100, 1)
    except Exception:
        return 0.0

def snapshot_loop():
    while True:
        STATE["burst_count"] += 1
        STATE["ram_pct"] = read_ram_pct()
        raw = json.dumps(STATE, sort_keys=True).encode("utf-8")
        STATE["sha256"] = hashlib.sha256(raw).hexdigest()[:16]
        if STATE["burst_count"] % 3 == 0:
            tmp = SNAP_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(STATE, f, indent=2)
            os.replace(tmp, SNAP_FILE)
        time.sleep(5)

class Pulse8501Handler(http.server.BaseHTTPRequestHandler):
    def _reply(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        self._reply(STATE)

    def do_POST(self):
        STATE["burst_count"] += 1
        self._reply({"ok": True, "linked": 8501, "state": STATE})

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    threading.Thread(target=snapshot_loop, daemon=True).start()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", 8501), Pulse8501Handler) as srv:
        srv.serve_forever()
