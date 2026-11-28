import json
import time
import os
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer

SAVE_FILE = os.path.expanduser("~/live-command-center/vector_8160_state.json")

class Vector8160Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        payload = {
            "node": 8160,
            "status": "ONLINE",
            "role": "VECTOR_RELAY",
            "timestamp": int(time.time())
        }
        try:
            with open(SAVE_FILE, "w") as f:
                json.dump(payload, f)
        except Exception:
            pass
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

class ReusableServer(HTTPServer):
    allow_reuse_address = True
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

if __name__ == "__main__":
    srv = ReusableServer(("0.0.0.0", 8160), Vector8160Handler)
    print("✅ VECTOR NODE :8160 ONLINE", flush=True)
    srv.serve_forever()
