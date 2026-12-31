import json, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RELAYS = {
    8090: "ARCTIC-SAT-CORE",
    8099: "TELEMETRY-RELAY",
    8100: "MCP-BRIDGE",
}

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

def make_handler(port, name):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): return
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

            body = json.dumps({"status": "ok", "service": name, "port": port, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    return H

def start_if_free(port, name):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.15):
            return
    except OSError:
        srv = ReusableServer(("0.0.0.0", port), make_handler(port, name))
        threading.Thread(target=srv.serve_forever, daemon=True).start()

if __name__ == "__main__":
    for p, n in RELAYS.items():
        start_if_free(p, n)
    while True:
        time.sleep(60)
