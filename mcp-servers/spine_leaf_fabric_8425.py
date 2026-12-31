#!/usr/bin/env python3
import json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8425
CFG = Path.home() / "projects/GIT-BASH/config/v970_dc_node_parity.json"
TOKEN_FILE = Path.home() / "projects/GIT-BASH/config/.fabric_api_token"

if not TOKEN_FILE.exists():
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text("astra-quad-mesh-token-v970", encoding="utf-8")
API_TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPINE-LEAF FULL-MESH MULTI-HOST FABRIC (:8425)</title>
<style>
body{background:#020617;color:#e2e8f0;font:11.5px monospace;padding:12px}
.card{background:#0f172a;border:1px solid #38bdf8;border-radius:5px;padding:10px;margin-bottom:10px}
input,button{background:#020617;color:#e2e8f0;border:1px solid #38bdf8;padding:4px 7px;font:11px monospace;border-radius:3px}
button{background:#38bdf8;color:#020617;font-weight:700;cursor:pointer}
</style></head><body>
<div class="card"><b style="color:#38bdf8">DATA CENTER NODE PARITY // 3-TIER SPINE-LEAF FULL-MESH (:8425)</b>
<div>ECC DDR5 · Quad-Socket CPU · Hot-Swap NVMe U.3 · 48U Racks + A/B PDUs · 3.2Tb/s Core / 1.6Tb/s Spine / 400GbE Leaf</div></div>
<div class="card"><b>LINK REMOTE HOST / BACKUP NODE (API TOKEN AUTH)</b><br><br>
<input id="hid" placeholder="HOST-ID (e.g. REMOTE-NODE-05)">
<input id="hep" placeholder="http://10.0.0.5:8395">
<input id="tok" value="astra-quad-mesh-token-v970">
<button onclick="addHost()">+ LINK NODE</button></div>
<div class="card"><b>ACTIVE MULTI-HOST &amp; BACKUP TOPOLOGY</b><pre id="out">Loading...</pre></div>
<script>
async function load(){
  const d = await (await fetch('/api/fabric')).json();
  document.getElementById('out').textContent = JSON.stringify(d, null, 2);
}
async function addHost(){
  await fetch('/api/register', {
    method:'POST',
    headers:{'Content-Type':'application/json','X-ASTRA-TOKEN':document.getElementById('tok').value},
    body:JSON.stringify({host_id:document.getElementById('hid').value,endpoint:document.getElementById('hep').value,role:'REMOTE_EDGE_NODE'})
  });
  load();
}
load(); setInterval(load, 8000);
</script><script src="http://localhost:3001/static/v997_top_nav_bar.js" defer></script>
</body></html>"""

class ReuseServer(ThreadingHTTPServer):
    allow_reuse_address = True

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload, ctype="application/json"):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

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
        if self.path.startswith("/api/fabric"):
            data = json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}
            data["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
            self._send(200, data)
            return
        self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        if self.path.startswith("/api/register"):
            if self.headers.get("X-ASTRA-TOKEN", "") != API_TOKEN:
                self._send(401, {"error": "INVALID_API_TOKEN"})
                return
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            data = json.loads(CFG.read_text(encoding="utf-8"))
            hosts = data.setdefault("multi_host_fabric", {}).setdefault("registered_hosts", [])
            hosts.append({
                "host_id": req.get("host_id") or f"REMOTE-{len(hosts)+1}",
                "role": req.get("role", "REMOTE_NODE"),
                "endpoint": req.get("endpoint", "http://127.0.0.1:8395"),
                "status": "AUTHENTICATED_ONLINE"
            })
            CFG.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self._send(200, {"ok": True, "total_hosts": len(hosts)})
            return
        self._send(404, {"error": "NOT_FOUND"})

    def log_message(self, *a): pass

if __name__ == "__main__":
    ReuseServer(("127.0.0.1", PORT), Handler).serve_forever()
