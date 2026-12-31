import json
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path.home() / "projects/GIT-BASH/mcp-servers"
STATE_FILE = BASE_DIR / "mesh_state.json"
SNAPSHOT_FILE = BASE_DIR / "mesh_snapshot.json"
HUD_PORT = int(os.getenv("MESH_HUD_PORT", "8320"))

DEFAULT_NODES = {
    "git-bash-mcp": {"host": "127.0.0.1", "port": 8310, "role": "MCP SSE Node"},
    "mesh-hub-hud": {"host": "127.0.0.1", "port": HUD_PORT, "role": "Mesh Router & HUD"},
    "astra-ws-hub": {"host": "127.0.0.1", "port": 8088, "role": "WebSocket Telemetry"},
    "alstra-core": {"host": "127.0.0.1", "port": 8090, "role": "Core Engine"}
}

def load_nodes():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    STATE_FILE.write_text(json.dumps(DEFAULT_NODES, indent=2))
    return DEFAULT_NODES

def check_tcp(host: str, port: int, timeout: float = 0.6) -> tuple[bool, float]:
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            ms = round((time.perf_counter() - t0) * 1000, 1)
            return True, ms
    except Exception:
        return False, 0.0

def poll_mesh() -> dict:
    nodes = load_nodes()
    results = {}
    online_count = 0
    for name, cfg in nodes.items():
        ok, latency = check_tcp(cfg["host"], int(cfg["port"]))
        if ok:
            online_count += 1
        results[name] = {
            "host": cfg["host"],
            "port": cfg["port"],
            "role": cfg.get("role", "Node"),
            "status": "ONLINE" if ok else "OFFLINE",
            "latency_ms": latency
        }
    snapshot = {
        "updated_epoch": int(time.time()),
        "online": online_count,
        "total": len(nodes),
        "nodes": results
    }
    SNAPSHOT_FILE.write_text(json.dumps(snapshot, indent=2))
    return snapshot

HTML_HUD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>GIT BASH // ECOSYSTEM MESH</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at 50% 45%, #0c192c 0%, #050911 75%);
    color: #e0f7fa; font-family: monospace;
    height: 100vh; width: 100vw; overflow: hidden;
    display: flex; flex-direction: column; justify-content: space-between; padding: 14px;
  }
  header {
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1px solid #00e5ff44; padding-bottom: 8px;
  }
  .title { font-size: 1.1rem; font-weight: bold; color: #00e5ff; letter-spacing: 2px; }
  .badge { padding: 4px 10px; border: 1px solid #00e676; color: #00e676; border-radius: 4px; font-size: 0.85rem; }
  .main {
    display: grid; grid-template-columns: 1.1fr 1.4fr; gap: 14px;
    height: calc(100vh - 88px); align-items: center;
  }
  .radar-box {
    height: 100%; border: 1px solid #00e5ff33; border-radius: 8px;
    display: flex; align-items: center; justify-content: center; position: relative;
    background: repeating-radial-gradient(circle, transparent 0 38px, #00e5ff14 39px 40px);
  }
  .core-ring {
    width: 150px; height: 150px; border-radius: 50%;
    border: 2px solid #00e5ff; box-shadow: 0 0 25px #00e5ff55, inset 0 0 20px #00e5ff33;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; background: #06101ecc;
  }
  .grid {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; height: 100%;
    align-content: stretch;
  }
  .card {
    border: 1px solid #00e5ff33; background: #081220cc; border-radius: 6px;
    padding: 12px; display: flex; flex-direction: column; justify-content: space-between;
  }
  .card.online { border-left: 4px solid #00e676; }
  .card.offline { border-left: 4px solid #ff1744; }
  .node-name { font-size: 0.95rem; font-weight: bold; color: #fff; }
  .node-role { font-size: 0.75rem; color: #80deea; }
  .node-meta { display: flex; justify-content: space-between; font-size: 0.8rem; margin-top: 8px; }
  .st-on { color: #00e676; font-weight: bold; }
  .st-off { color: #ff1744; font-weight: bold; }
  footer { font-size: 0.75rem; color: #4dd0e1; display: flex; justify-content: space-between; }
</style>
</head>
<body>
  <header>
    <div class="title">GIT BASH // ECOSYSTEM MESH HUD</div>
    <div class="badge" id="summary">SYNCING...</div>
  </header>
  <div class="main">
    <div class="radar-box">
      <div class="core-ring">
        <div style="font-size:0.75rem;color:#80deea;">ACTIVE MESH</div>
        <div id="ratio" style="font-size:1.5rem;font-weight:bold;color:#00e5ff;">0 / 0</div>
        <div style="font-size:0.7rem;color:#00e676;">LOCAL LOCK</div>
      </div>
    </div>
    <div class="grid" id="nodes"></div>
  </div>
  <footer>
    <span>STATE: ~/projects/GIT-BASH/mcp-servers/mesh_state.json</span>
    <span id="cycle">POLL: 2.0s</span>
  </footer>
<script>
async function refresh() {
  try {
    const r = await fetch('/api/mesh');
    const data = await r.json();
    document.getElementById('summary').textContent = `ONLINE: ${data.online}/${data.total}`;
    document.getElementById('ratio').textContent = `${data.online} / ${data.total}`;
    const container = document.getElementById('nodes');
    container.innerHTML = '';
    for (const [name, info] of Object.entries(data.nodes)) {
      const isOn = info.status === 'ONLINE';
      const card = document.createElement('div');
      card.className = `card ${isOn ? 'online' : 'offline'}`;
      card.innerHTML = `
        <div>
          <div class="node-name">${name}</div>
          <div class="node-role">${info.role}</div>
        </div>
        <div class="node-meta">
          <span>${info.host}:${info.port}</span>
          <span class="${isOn ? 'st-on' : 'st-off'}">${info.status} ${isOn ? '('+info.latency_ms+'ms)' : ''}</span>
        </div>`;
      container.appendChild(card);
    }
  } catch (e) {}
}
refresh();
setInterval(refresh, 8000);
</script>
</body>
</html>
"""

class MeshHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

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

        if self.path == "/api/mesh":
            payload = json.dumps(poll_mesh()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_HUD.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

if __name__ == "__main__":
    poll_mesh()
    server = ThreadingHTTPServer(("127.0.0.1", HUD_PORT), MeshHandler)
    print(f"Mesh HUD listening on http://127.0.0.1:{HUD_PORT}")
    server.serve_forever()
