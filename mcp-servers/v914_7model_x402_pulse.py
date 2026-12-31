import json, os, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELS = ("ASTRA-CORE-V900", "ALSTRA-GATEWAY", "MESH3D-SPATIAL", "SOLAR-SAT-V913", "X402-SETTLEMENT", "GA102-RTX3090", "EXOMINER-KEPLER")

def pulse():
    load = os.getloadavg() if hasattr(os, "getloadavg") else (0.42, 0.38, 0.31)
    settlements, wallets = 0, 0
    db = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")
    if os.path.exists(db):
        c = sqlite3.connect(db)
        try:
            settlements = c.execute("SELECT COUNT(*) FROM x402_settlements").fetchone()[0]
            wallets = c.execute("SELECT COUNT(*) FROM active_wallets").fetchone()[0]
        except Exception:
            pass
        c.close()
    return {
        "v": "v914", "node": "GREENSBORO-NODE-01", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "htop_load": [round(x, 2) for x in load], "active_models": list(MODELS),
        "x402": {"settlements": settlements, "active_wallets": wallets}
    }

class H(BaseHTTPRequestHandler):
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

        b = json.dumps(pulse(), indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("localhost", 8373), H).serve_forever()
