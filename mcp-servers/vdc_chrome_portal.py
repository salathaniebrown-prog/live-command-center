#!/usr/bin/env python3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, socket, sys, urllib.request

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8350
NODES = [
    (8321, "3D MESH COCKPIT", "Three.js Spatial Core"),
    (8350, "VDC ALPHA PORTAL", "Primary Chrome Hypervisor"),
    (8355, "VDC BETA TWIN", "Piedmont-East Mirror"),
    (8366, "PC GFX + COMFY 24/7", "Gzip + Workflows + Sat/Solar"),
    (8395, "TELEMETRY LEDGER", "SQLite WAL & HTOP"),
    (8435, "SECURITY & SQL VM", "Shell Catcher + Sentinel"),
    (8499, "HONEYPOT TRAP", "Active Probe Sensor"),
]
NAV = '<div style="position:sticky;top:0;z-index:9999;display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 12px;background:#090d16;border-bottom:1px solid #1e3a5f;font-family:monospace;font-size:11px"><b style="color:#38bdf8;margin-right:6px">ASTRA VDC //</b><a href="http://localhost:8321" style="color:#c084fc;text-decoration:none;padding:3px 7px;border:1px solid #4c1d95;border-radius:5px">:8321 3D-MESH</a><a href="http://localhost:8350" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8350 VDC-ALPHA</a><a href="http://localhost:8350/?twin=beta" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8355 VDC-BETA</a><a href="http://localhost:8366" style="color:#4ade80;text-decoration:none;padding:3px 7px;border:1px solid #14532d;border-radius:5px">:8366 GFX+SAT</a><a href="http://localhost:8435" style="color:#fb7185;text-decoration:none;padding:3px 7px;border:1px solid #881337;border-radius:5px">:8435 SEC+SQLVM</a><a href="http://localhost:8090/forensic" style="color:#fbbf24;text-decoration:none;padding:3px 7px;border:1px solid #b45309;border-radius:5px">:8090 FORENSIC</a></div>'

def _up(p):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.08)
        return s.connect_ex(("127.0.0.1", p)) == 0

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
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
        if self.path.startswith("/api"):
            raw = json.dumps({"port": PORT, "nodes": [{"port": p, "name": n, "up": _up(p)} for p, n, _ in NODES]}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(raw); return
        cards = "".join(f'<a href="http://localhost:{p}" target="_blank" style="text-decoration:none;color:inherit"><div style="background:#0f172a;border:1px solid {"#22c55e" if _up(p) else "#ef4444"};border-radius:8px;padding:10px"><div style="font-size:11px;color:#38bdf8">:{p} // {n}</div><div style="font-size:12px;margin-top:4px;color:#cbd5e1">{d}</div><div style="margin-top:6px;font-size:11px;color:{"#4ade80" if _up(p) else "#f87171"}"><b>{"● ONLINE" if _up(p) else "○ BINDING"}</b></div></div></a>' for p, n, d in NODES)
        html = f"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="10"><title>ASTRA VDC :{PORT}</title></head><body style="margin:0;background:#020617;color:#f8fafc;font-family:monospace">{NAV}<div style="padding:14px"><h3 style="margin:0 0 10px;color:#38bdf8">ASTRA VIRTUAL DATACENTER // NODE :{PORT}</h3><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:10px">{cards}</div><iframe src="http://localhost:8435" style="width:100%;height:500px;border:1px solid #1e293b;border-radius:8px;margin-top:12px;background:#090d16"></iframe></div></body></html>""".encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(html)

ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

# --- v1069 ADDITIVE VDC ALPHA/BETA TWIN MESH HOOK ---
for _cls in list(globals().values()):
    if isinstance(_cls, type) and hasattr(_cls, "do_GET") and _cls.__name__ != "BaseHTTPRequestHandler":
        _orig_vdc_get = _cls.do_GET
        def _make_vdc_wrap(orig):
            def _wrap(self):
                if self.path == "/static/v1069_vdc_ui.js":
                    import importlib.util
                    from pathlib import Path
                    spec = importlib.util.spec_from_file_location("ui1069", str(Path.home() / "projects/GIT-BASH/scripts/v1069_ui_overlays.py"))
                    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
                    b = mod.VDC_JS_1069.encode()
                    self.send_response(200); self.send_header("Content-Type", "application/javascript")
                    self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
                if self.path.startswith("/api/v1069/twin_mesh"):
                    import urllib.request
                    data = urllib.request.urlopen("http://localhost:8366/api/v1069/telemetry_bridge", timeout=1.5).read()
                    self.send_response(200); self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
                if self.path == "/" or self.path.startswith("/?"):
                    import gzip
                    orig_w = self.wfile.write
                    def _inj_vdc(data):
                        tag = b'<script src="/static/v1069_vdc_ui.js"></script></body>'
                        if len(data) > 2 and data[:2] == b'\x1f\x8b':
                            raw = gzip.decompress(data)
                            if b'</body>' in raw and b'v1069_vdc_ui.js' not in raw:
                                data = gzip.compress(raw.replace(b'</body>', tag))
                        elif b'</body>' in data and b'v1069_vdc_ui.js' not in data:
                            data = data.replace(b'</body>', tag)
                        return orig_w(data)
                    self.wfile.write = _inj_vdc
                return orig(self)
            return _wrap
        _cls.do_GET = _make_vdc_wrap(_orig_vdc_get)
