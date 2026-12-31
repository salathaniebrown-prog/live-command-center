import json, math, os, py_compile, socket, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPOS = {
    "ASTRA": os.path.expanduser("~/astra-enterprise-core"),
    "ALSTRA": os.path.expanduser("~/alstra-workspace/live-command-center"),
    "GIT-BASH": os.path.expanduser("~/projects/GIT-BASH"),
}
PORTS = (8080, 8088, 8090, 8310, 8321, 8322, 8325, 8330, 8335, 8340, 8350, 8355, 8366, 8368, 8370, 8371, 8472, 8501)
DB = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")

def telemetry():
    now = time.time()
    up = 0
    pmap = {}
    for p in PORTS:
        s = socket.socket()
        s.settimeout(0.1)
        ok = s.connect_ex(("localhost", p)) == 0
        s.close()
        up += int(ok)
        pmap[str(p)] = "UP" if ok else "DOWN"
    repos = {}
    for k, path in REPOS.items():
        if not os.path.isdir(path): continue
        ok_c, err_c = 0, 0
        for dp, dns, fns in os.walk(path):
            dns[:] = [d for d in dns if d not in (".git", "__pycache__", "node_modules", ".jeti_virtual_env")]
            for f in fns:
                if f.endswith(".py"):
                    try:
                        py_compile.compile(os.path.join(dp, f), doraise=True)
                        ok_c += 1
                    except Exception:
                        err_c += 1
        repos[k] = {"ok": ok_c, "err": err_c}
    return {
        "v": "v913", "node": "GREENSBORO-NODE-01",
        "solar_wm2": round(1361.0 * (0.95 + 0.04 * math.sin(now * 0.01)), 2),
        "orbital_kw": round(428.5 + 18.2 * math.cos(now * 0.05), 2),
        "ports_up": f"{up}/{len(PORTS)}", "ports": pmap, "repos": repos
    }

HTML = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>V913 TRIPLE</title>
<style>body{{background:#030712;color:#00f0ff;font-family:Calibri,sans-serif;padding:12px}}pre{{color:#39ff14}}</style>
</head><body><h3>TRIPLE ASTRA // ALSTRA // GIT-BASH V913 (:8371)</h3><pre id="out"></pre>
{chr(60)}script>async function u(){{const r=await fetch('/api');document.getElementById('out').innerText=JSON.stringify(await r.json(),null,2)}}u();setInterval(u,3000);{chr(60)}/script><script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body></html>"""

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

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        b = json.dumps(telemetry(), indent=2).encode() if self.path.startswith("/api") else HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json" if self.path.startswith("/api") else "text/html")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("localhost", 8371), H).serve_forever()