#!/usr/bin/env python3
import http.server, os, socketserver

ROOT = os.path.expanduser("~/live-command-center")
UI_FILE = os.path.join(ROOT, "pc_ui.html")

class HudHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html", "/hud"):
            data = open(UI_FILE, "rb").read() if os.path.exists(UI_FILE) else b"<h1>pc_ui.html missing</h1>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(404)
        self.end_headers()
    def log_message(self, *a): pass

class ThreadedHUD(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

with ThreadedHUD(("127.0.0.1", 8088), HudHandler) as httpd:
    print("VISUAL HUD 8088 LIVE", flush=True)
    httpd.serve_forever()
