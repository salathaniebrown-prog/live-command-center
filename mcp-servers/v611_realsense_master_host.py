import json, socket, subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path.home() / "projects" / "GIT-BASH"
STATIC = ROOT / "static"
HTTPServer.allow_reuse_address = True
PORTS = (8321, 8310, 8330, 8335, 8090)

def check_ports():
    out = {}
    for p in PORTS:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.2)
        out[str(p)] = "ONLINE" if s.connect_ex(("localhost", p)) == 0 else "STANDBY"
        s.close()
    return out

class MasterHandler(BaseHTTPRequestHandler):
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

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path == "/api/ports":
            data = json.dumps(check_ports()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path.startswith("/static/v611_canvas.js"):
            body = (STATIC / "v611_canvas.js").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.end_headers()
            self.wfile.write(body)
            return
        body = (STATIC / "v611_ui.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="ignore")
        note = "v611 live seal"
        if raw:
            try:
                note = json.loads(raw).get("note", note)
            except Exception:
                pass
        (ROOT / ".git" / "index.lock").unlink(missing_ok=True)
        subprocess.run(["git", "add", "-A"], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "commit", "--allow-empty", "-m", note], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT), capture_output=True, text=True).stdout.strip()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "commit": rev}).encode())

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8321), MasterHandler).serve_forever()
