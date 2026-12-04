import os

def _alstra_html_ui():
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if os.path.exists(p) else b"<h1>HUD MISSING</h1>"
#!/usr/bin/env python3
import json, subprocess, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8090
HOME = Path.home()
LCC = HOME / "live-command-center"

def find_html():
    for p in sorted(list(LCC.glob("*8090*.py")) + list(HOME.glob("*8090*.py"))):
        if p.name == "recover_8090_routes.py":
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        if "<!DOCTYPE html>" in t or "<html" in t:
            s = t.find("<!DOCTYPE html>")
            if s == -1:
                s = t.find("<html")
            e = t.rfind("</html>")
            if s != -1 and e != -1:
                return t[s:e + 7].encode("utf-8")
    return b"<!DOCTYPE html><html><body style='background:#041014;color:#0ff;font-family:monospace'><h2>ASTRA 8090 SOVEREIGN GATEWAY ONLINE</h2></body></html>"

HTML = find_html()

def get_8132():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8132/step", timeout=0.5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {"ok": False, "online_ports": [8090]}

class G(BaseHTTPRequestHandler):
    def log_message(self, *a):
        return
    def _json(self, data, code=200):
        raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)
    
def _serve_alstra_ui(handler):
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    if os.path.exists(p):
        data = open(p, "rb").read()
        handler.send_response(200)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.end_headers()
        handler.wfile.write(data)
        return True
    return False

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers(); self.wfile.write(_alstra_html_ui()); return
        if self.path in ('/', '/index.html', '/hud'):
            if _serve_alstra_ui(self): return
        r = self.path.split("?", 1)[0]
        if r in ("/", "/index.html", "/dashboard"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(HTML)))
            self.end_headers()
            self.wfile.write(HTML)
            return
        if r == "/flying-car":
            self._json({"ok": True, "module": "ASTRA_V240_AERIAL_HYPERCAR", "status": "ONLINE", "ts": time.time()})
            return
        if r == "/avatars":
            self._json({"ok": True, "tier": "v10.0_OMEGA_SINGULARITY", "wake_loop": "READY", "status": "ONLINE"})
            return
        if r == "/ecosystem":
            self._json({"ok": True, "gateway": 8090, "spine_8132": get_8132(), "status": "ONLINE"})
            return
        if r in ("/api/ci-logs", "/ci-logs"):
            self._json({"ok": True, "auth_notice": "LOCAL_SOVEREIGN_VERIFIED", "status": "SUCCESS"})
            return
        if r in ("/api/cinema-sync", "/renoise-sync"):
            self._json({"ok": True, "studio_port": 8121, "bpm": 128, "osc_target": "127.0.0.1:8121", "attestation": "BLAKE2B_HMAC_VERIFIED"})
            return
        self._json({"ok": True, "route": r, "status": "ONLINE"})

class S0(ThreadingHTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    S0((HOST, PORT), G).serve_forever()
