import glob, json, os, py_compile, socket, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPOS = {
    "GIT-BASH": os.path.expanduser("~/projects/GIT-BASH"),
    "alstra-workspace": os.path.expanduser("~/alstra-workspace"),
    "astra-enterprise-core": os.path.expanduser("~/astra-enterprise-core"),
}

PORTS = (8080, 8088, 8090, 8310, 8321, 8322, 8325, 8330, 8335, 8340, 8350, 8355, 8366, 8368, 8372, 8472, 8501)

def run_virtual_audit():
    t0 = time.time()
    port_map = {}
    up_count = 0
    for p in PORTS:
        s = socket.socket()
        s.settimeout(0.15)
        ok = s.connect_ex(("127.0.0.1", p)) == 0
        s.close()
        port_map[str(p)] = "UP" if ok else "DOWN"
        up_count += int(ok)

    repo_stats = {}
    for name, path in REPOS.items():
        if not os.path.isdir(path):
            continue
        passed, failed, errs = 0, 0, []
        for dp, dns, fns in os.walk(path):
            dns[:] = [d for d in dns if d not in (".git", "__pycache__", "node_modules", ".jeti_virtual_env", ".venv", "venv")]
            for fn in fns:
                if fn.endswith(".py"):
                    fp = os.path.join(dp, fn)
                    try:
                        py_compile.compile(fp, doraise=True)
                        passed += 1
                    except py_compile.PyCompileError as e:
                        failed += 1
                        errs.append(f"{os.path.relpath(fp, path)}: {e.msg}")
        repo_stats[name] = {"passed": passed, "failed": failed, "errors": errs[:5]}

    return {
        "version": "v910-virtual-audit",
        "node": "GREENSBORO-NODE-01",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "scan_ms": round((time.time() - t0) * 1000, 1),
        "ports_online": f"{up_count}/{len(PORTS)}",
        "ports": port_map,
        "repos": repo_stats,
    }

HTML_HUD = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"><title>ASTRA // REAL-TIME VIRTUAL AUDIT (:8368)</title>
<style>
  body { background:#05080f; color:#00f0ff; font-family:monospace; padding:18px; }
  h2 { color:#39ff14; margin-bottom:4px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px; margin-top:14px; }
  .card { background:#0b1220; border:1px solid #1e3a5f; border-radius:6px; padding:12px; }
  .up { color:#39ff14; font-weight:bold; }
  .dn { color:#ff3b5c; font-weight:bold; }
  pre { white-space:pre-wrap; font-size:12px; color:#a5f3fc; }
</style>
</head>
<body>
  <h2>ASTRA // ALSTRA REAL-TIME VIRTUAL AUDIT</h2>
  <div id="meta">Scanning live telemetry...</div>
  <div class="grid">
    <div class="card"><h3>LIVE PORT MATRIX (17)</h3><div id="ports"></div></div>
    <div class="card"><h3>TRI-REPO SYNTAX & WORKFLOW HEALTH</h3><pre id="repos"></pre></div>
  </div>
<script>
async function refresh() {
  const r = await fetch('/api/audit');
  const d = await r.json();
  document.getElementById('meta').innerText = `Node: ${d.node} | Updated: ${d.ts} | Scan: ${d.scan_ms}ms | Ports: ${d.ports_online}`;
  document.getElementById('ports').innerHTML = Object.entries(d.ports)
    .map(([p,s]) => `<div>:${p} -> <span class="${s==='UP'?'up':'dn'}">${s}</span></div>`).join('');
  document.getElementById('repos').innerText = JSON.stringify(d.repos, null, 2);
}
refresh();
setInterval(refresh, 4000);
</script>
<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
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
        if self.path.startswith("/api/audit"):
            body = json.dumps(run_virtual_audit(), indent=2).encode("utf-8")
            ctype = "application/json"
        else:
            body = HTML_HUD.encode("utf-8")
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8368), Handler)
    print("v910 Real-Time Virtual Audit online on http://127.0.0")
    srv.serve_forever()