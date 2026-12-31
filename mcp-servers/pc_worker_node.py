from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, subprocess, time, os, platform

class WorkerHandler(BaseHTTPRequestHandler):
    def _send(self, code, data):
        body = json.dumps(data, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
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

        if self.path == "/health":
            self._send(200, {"status": "ONLINE", "host": platform.node(), "cores": os.cpu_count(), "ts": time.strftime("%H:%M:%S")})
        else:
            self._send(200, {"v": "pc-worker-v943", "port": 8500, "endpoints": ["/health", "POST /run"]})

    def do_POST(self):
        if self.path != "/run":
            self._send(404, {"error": "not found"}); return
        n = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(n).decode() or "{}")
        code = payload.get("code", "")
        if not code:
            self._send(400, {"error": "missing python code"}); return
        t0 = time.time()
        try:
            res = subprocess.run(["python3", "-c", code], capture_output=True, text=True, timeout=60)
            self._send(200, {"ok": res.returncode == 0, "stdout": res.stdout, "stderr": res.stderr, "sec": round(time.time() - t0, 3)})
        except Exception as e:
            self._send(500, {"ok": False, "error": str(e)})

    def log_message(self, *a): pass

if __name__ == "__main__":
    print("[/] PC WORKER RECEIVER LISTENING ON 0.0.0.0:8500")
    ThreadingHTTPServer(("0.0.0.0", 8500), WorkerHandler).serve_forever()
