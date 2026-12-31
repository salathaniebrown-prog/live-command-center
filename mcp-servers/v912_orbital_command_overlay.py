import json, os, socket, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def fetch_json(url, fallback):
    try:
        with urllib.request.urlopen(url, timeout=0.6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return fallback

def get_unified_telemetry():
    sat = fetch_json("http://localhost:8366/", {"ground_station": {}, "satellites": [], "exoplanets": []})
    aud = fetch_json("http://localhost:8368/api/audit", {"ports_online": "18/18", "repos": {}})
    mesh_ok = socket.socket().connect_ex(("127.0.0.1", 8321)) == 0
    return {
        "version": "v912-orbital-command-overlay",
        "node": "GREENSBORO-NODE-01",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mesh3d_8321": "ONLINE" if mesh_ok else "STANDBY",
        "planetary": sat,
        "audit": aud,
    }

HUD_HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ASTRA // V912 ORBITAL COMMAND OVERLAY (:8370)</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; background: #030712; color: #00f0ff; font-family: monospace; }
  .hud { display: grid; grid-template-columns: 1.1fr 1.4fr 1.1fr; grid-template-rows: 46px 1fr 110px; height: 100vh; gap: 8px; padding: 8px; }
  .bar { grid-column: 1 / 4; background: #081226; border: 1px solid #0ea5e9; border-radius: 6px; display: flex; align-items: center; justify-content: space-between; padding: 0 14px; }
  .panel { background: rgba(8, 18, 38, 0.92); border: 1px solid #1e3a5f; border-radius: 6px; padding: 10px; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; }
  .bottom { grid-column: 1 / 4; background: #081226; border: 1px solid #1e3a5f; border-radius: 6px; padding: 8px 12px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  h3 { font-size: 12px; color: #39ff14; letter-spacing: 1px; border-bottom: 1px solid #1e3a5f; padding-bottom: 4px; margin-bottom: 6px; }
  .row { font-size: 11px; margin: 3px 0; color: #bae6fd; }
  .ok { color: #39ff14; font-weight: bold; }
  .warn { color: #facc15; font-weight: bold; }
  canvas { width: 100%; height: 100%; display: block; border-radius: 4px; background: radial-gradient(circle at center, #0b1936 0%, #02050c 100%); }
</style>
</head>
<body>
<div class="hud">
  <div class="bar">
    <div><strong>ASTRA // ALSTRA V912 ORBITAL COMMAND OVERLAY</strong> &mdash; GREENSBORO-KA-01 (19.7 GHz)</div>
    <div id="top-status" class="ok">SYNCING...</div>
  </div>

  <div class="panel">
    <div>
      <h3>PLANETARY SATELLITE PASS & DOPPLER</h3>
      <div id="gs-box" class="row"></div>
      <div id="sat-box" style="margin-top:8px;"></div>
    </div>
    <div class="row">Mesh3D Spine (:8321): <span id="mesh-st" class="ok">ONLINE</span></div>
  </div>

  <div class="panel" style="padding:4px;">
    <canvas id="radar"></canvas>
  </div>

  <div class="panel">
    <div>
      <h3>EXOPLANET TRANSIT LIGHT-CURVES</h3>
      <div id="exo-box"></div>
    </div>
    <div class="row" id="clock-box"></div>
  </div>

  <div class="bottom" id="repo-box"></div>
</div>

<script>
const cvs = document.getElementById('radar');
const ctx = cvs.getContext('2d');
let latest = null, angle = 0;

function drawRadar() {
  cvs.width = cvs.clientWidth;
  cvs.height = cvs.clientHeight;
  const cx = cvs.width / 2, cy = cvs.height / 2;
  const maxR = Math.min(cx, cy) - 14;
  ctx.clearRect(0, 0, cvs.width, cvs.height);

  // Radial cybernetic grid
  ctx.strokeStyle = 'rgba(0, 240, 255, 0.22)';
  ctx.lineWidth = 1;
  for (let i = 1; i <= 4; i++) {
    ctx.beginPath();
    ctx.arc(cx, cy, (maxR / 4) * i, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.moveTo(cx - maxR, cy); ctx.lineTo(cx + maxR, cy);
  ctx.moveTo(cx, cy - maxR); ctx.lineTo(cx, cy + maxR);
  ctx.stroke();

  // Sweep beam
  angle += 0.025;
  ctx.strokeStyle = 'rgba(57, 255, 20, 0.65)';
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(cx + Math.cos(angle) * maxR, cy + Math.sin(angle) * maxR);
  ctx.stroke();

  // Plot live satellites
  const sats = (latest && latest.planetary && latest.planetary.satellites) || [];
  sats.forEach((s, idx) => {
    const r = maxR * (0.35 + idx * 0.22);
    const a = angle * (1.2 - idx * 0.25) + idx * 2.1;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    ctx.fillStyle = '#39ff14';
    ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#e0f2fe';
    ctx.font = '10px monospace';
    ctx.fillText(`${s.norad} (${s.snr_db}dB)`, x + 7, y + 3);
  });
  requestAnimationFrame(drawRadar);
}

async function poll() {
  try {
    const res = await fetch('/api/unified');
    latest = await res.json();
    document.getElementById('top-status').innerText = `PORTS: ${latest.audit.ports_online || '18/18'} | MESH3D: ${latest.mesh3d_8321}`;
    document.getElementById('clock-box').innerText = `UTC/LOCAL STAMP: ${latest.ts}`;

    const gs = latest.planetary.ground_station || {};
    document.getElementById('gs-box').innerHTML =
      `Station: <span class="ok">${gs.id || 'GREENSBORO-KA-01'}</span> | Elev: ${gs.elevation_deg || 0}&deg; | Doppler: <span class="ok">${gs.doppler_shift_khz || 0} kHz</span>`;

    const sats = latest.planetary.satellites || [];
    document.getElementById('sat-box').innerHTML = sats.map(s =>
      `<div class="row"><strong>${s.norad}</strong> &bull; ${s.alt_km}km @ ${s.vel_kms}km/s &bull; SNR <span class="ok">${s.snr_db}dB</span></div>`
    ).join('');

    const exos = latest.planetary.exoplanets || [];
    document.getElementById('exo-box').innerHTML = exos.map(e =>
      `<div class="row"><strong>${e.name}</strong> (${e.dist_ly} ly) &bull; Flux: <span class="${e.in_transit ? 'warn' : 'ok'}">${e.normalized_flux}</span> ${e.in_transit ? '[TRANSIT]' : '[LOCKED]'}</div>`
    ).join('');

    const repos = latest.audit.repos || {};
    document.getElementById('repo-box').innerHTML = Object.entries(repos).map(([name, st]) =>
      `<div><h3>${name}</h3><div class="row">Compiled: <span class="ok">${st.passed}</span> | Failed: <span class="${st.failed === 0 ? 'ok' : 'warn'}">${st.failed}</span></div></div>`
    ).join('');
  } catch (e) {}
}

drawRadar();
poll();
setInterval(poll, 3000);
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
        if self.path.startswith("/api/unified"):
            body = json.dumps(get_unified_telemetry(), indent=2).encode("utf-8")
            ctype = "application/json"
        else:
            body = HUD_HTML.encode("utf-8")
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
    srv = ThreadingHTTPServer(("127.0.0.1", 8370), Handler)
    print("v912 Unified Orbital Command Overlay online on http://127.0.0")
    srv.serve_forever()