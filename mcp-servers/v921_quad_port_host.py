import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SLOTS = {3000: "EagleEyes-Command", 3500: "License-Payout", 8090: "Alstra-Core-GW", 8152: "Telemetry-Bridge"}

def serve(port, name):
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

            b = json.dumps({"port": port, "service": name, "status": "ONLINE"}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
        def log_message(self, *a): pass
    try: ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    except Exception: pass

if __name__ == "__main__":
    for p, n in SLOTS.items():
        threading.Thread(target=serve, args=(p, n), daemon=True).start()
    threading.Event().wait()
