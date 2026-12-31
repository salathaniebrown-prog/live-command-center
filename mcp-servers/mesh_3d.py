from termux_no_crash_guard import apply_termux_stability
apply_termux_stability()
#!/usr/bin/env python3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, pathlib, socket

PORT = 8321
NAV = '<div style="position:sticky;top:0;z-index:9999;display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 12px;background:#090d16;border-bottom:1px solid #1e3a5f;font-family:monospace;font-size:11px"><b style="color:#38bdf8;margin-right:6px">ASTRA VDC //</b><a href="http://localhost:8321" style="color:#c084fc;text-decoration:none;padding:3px 7px;border:1px solid #4c1d95;border-radius:5px;background:#1e293b;font-weight:bold;box-shadow:0 0 8px #38bdf8">:8321 3D-MESH</a><a href="http://localhost:8350" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8350 VDC-ALPHA</a><a href="http://localhost:8355" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8355 VDC-BETA</a><a href="http://localhost:8366" style="color:#4ade80;text-decoration:none;padding:3px 7px;border:1px solid #14532d;border-radius:5px">:8366 GFX+SAT</a><a href="http://localhost:8435" style="color:#fb7185;text-decoration:none;padding:3px 7px;border:1px solid #881337;border-radius:5px">:8435 SEC+SQLVM</a></div>'

HTML = f"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>ASTRA 3D OPENUSD MESH :8321</title></head>
<body style="margin:0;background:#020617;color:#f8fafc;font-family:monospace;overflow-x:hidden">{NAV}
<div style="padding:10px 14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px">
<b style="color:#c084fc">OPENUSD 6-LAYER 3D DIGITAL TWIN // PIEDMONT-EAST 258.4m ASL (2,048 GPUs / 128 RACKS)</b>
<span style="color:#4ade80;font-size:11px">PG25 LOOP + 800G OPTICAL FIBER + MULTI-NODE MESH</span></div>
<canvas id="c" style="width:100%;height:380px;display:block;background:#030712;border-top:1px solid #1e293b;border-bottom:1px solid #1e293b"></canvas>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px;padding:12px;font-size:11px">
<div style="background:#0f172a;border:1px solid #4c1d95;border-radius:6px;padding:8px"><b style="color:#c084fc">LAYER 01-02: USGS + SHELL</b><div style="color:#cbd5e1;margin-top:3px">258.4m ASL | 24 kPa Slab</div></div>
<div style="background:#0f172a;border:1px solid #0369a1;border-radius:6px;padding:8px"><b style="color:#38bdf8">LAYER 03: PG25 + 54V DC</b><div style="color:#cbd5e1;margin-top:3px">28C->38.5C | 18,325L Buffer</div></div>
<div style="background:#0f172a;border:1px solid #15803d;border-radius:6px;padding:8px"><b style="color:#4ade80">LAYER 04: 128x 48U RACKS</b><div style="color:#cbd5e1;margin-top:3px">SimReady | 94 kW/Rack</div></div>
<div style="background:#0f172a;border:1px solid #b45309;border-radius:6px;padding:8px"><b style="color:#fbbf24">LAYER 05: 800G FIBER + NODES</b><div style="color:#cbd5e1;margin-top:3px">6,072 Strands | 3-Node Mesh</div></div>
</div>
<script>
const cv=document.getElementById('c'),ctx=cv.getContext('2d');let a=0;
function proj(x,y,z,w,h){{const ca=Math.cos(a),sa=Math.sin(a);const rx=x*ca-z*sa,rz=x*sa+z*ca+260;const s=320/Math.max(60,rz);return [w/2+rx*s,h/2+(y*0.85-rz*0.12)*s];}}
function loop(){{cv.width=cv.clientWidth;cv.height=380;const w=cv.width,h=cv.height;ctx.clearRect(0,0,w,h);
ctx.strokeStyle='#1e293b';for(let g=-120;g<=120;g+=30){{let p1=proj(g,55,-120,w,h),p2=proj(g,55,120,w,h);ctx.beginPath();ctx.moveTo(...p1);ctx.lineTo(...p2);ctx.stroke();let q1=proj(-120,55,g,w,h),q2=proj(120,55,g,w,h);ctx.beginPath();ctx.moveTo(...q1);ctx.lineTo(...q2);ctx.stroke();}}
const colors=['#38bdf8','#4ade80','#c084fc','#fbbf24'];
for(let r=-1;r<=1;r+=2){{for(let i=-3;i<=3;i++){{const x=i*28,z=r*45,col=colors[(i+4)%4];ctx.strokeStyle=col;ctx.lineWidth=1.4;
const b=[proj(x-8,55,z-8,w,h),proj(x+8,55,z-8,w,h),proj(x+8,55,z+8,w,h),proj(x-8,55,z+8,w,h)];
const t=[proj(x-8,-25,z-8,w,h),proj(x+8,-25,z-8,w,h),proj(x+8,-25,z+8,w,h),proj(x-8,-25,z+8,w,h)];
for(let k=0;k<4;k++){{let n=(k+1)%4;ctx.beginPath();ctx.moveTo(...b[k]);ctx.lineTo(...b[n]);ctx.stroke();ctx.beginPath();ctx.moveTo(...t[k]);ctx.lineTo(...t[n]);ctx.stroke();ctx.beginPath();ctx.moveTo(...b[k]);ctx.lineTo(...t[k]);ctx.stroke();}}
}}}}
ctx.strokeStyle='#f43f5e';ctx.beginPath();ctx.moveTo(...proj(-84,-28,-45,w,h));ctx.lineTo(...proj(84,-28,45,w,h));ctx.stroke();
a+=0.008;requestAnimationFrame(loop);}}loop();
</script><div style="position:fixed;top:6px;right:6px;z-index:9999"><a href="http://localhost:8090/investor-brief" target="_blank" style="background:#fbbf24;color:#020617;padding:3px 8px;border-radius:4px;font-weight:800;text-decoration:none;margin-left:8px">:8090 COMMAND DECK</a></div>
<!-- v1076 IBM AGENTIC AI TOPOLOGY CORRELATION HUD -->
<div id="ibm-v1076-hud" style="position:fixed;bottom:10px;right:10px;z-index:9999;width:310px;background:rgba(4,12,24,0.92);border:1px solid #00e676;border-radius:6px;padding:8px 10px;color:#e0f7fa;font-family:monospace;font-size:11px;box-shadow:0 0 12px rgba(0,230,118,0.25);">
  <div style="display:flex;justify-content:space-between;color:#00e676;font-weight:bold;margin-bottom:4px;">
    <span>IBM AGENTIC IT // v1076</span>
    <span id="ibm-v1076-win">-- ms</span>
  </div>
  <div id="ibm-v1076-hops" style="color:#80deea;margin-bottom:4px;word-break:break-all;">Probing :8090 :8321 :8350 :8366 :8435...</div>
  <div id="ibm-v1076-diag" style="color:#b9f6ca;font-size:10px;">Initializing topology correlation...</div>
</div>
<script>
(function(){{
  async function pollIBM1076(){{
    try {{
      const r = await fetch("http://127.0.0");
      const d = await r.json();
      document.getElementById("ibm-v1076-win").textContent = (d.context_duration_ms||0) + " ms | " + Math.round((d.confidence||0)*100) + "%";
      document.getElementById("ibm-v1076-hops").innerHTML = (d.probes||[]).map(p =>
        `<span style="color:${{p.status==='UP'?'#00e676':'#ff5252'}}">:${{p.port}}[${{p.status==='UP'?p.latency_ms+'ms':'DOWN'}}]</span>`
      ).join(" ");
      document.getElementById("ibm-v1076-diag").textContent = d.root_cause_diagnosis || "";
    }} catch(e) {{}}
  }}
  pollIBM1076();
  setInterval(pollIBM1076, 4000);
}})();
</script>

<script>(function () {
  window.devicePixelRatio = 1.0;
  const API = "http://localhost:8375";
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;bottom:12px;left:12px;width:350px;background:#080e18;border:1px solid #00f0ff;color:#e6f7ff;font-family:Calibri,sans-serif;font-size:12px;padding:10px;z-index:9999;";
  box.innerHTML = "<div style='display:flex;justify-content:space-between;margin-bottom:6px;'><b>STORAGE // NASA // LEADGEN (:8375)</b><span id='gsl-st' style='color:#00ff9d;'>LIVE</span></div><div id='gsl-b'>Loading...</div><div id='gsl-n' style='margin-top:5px;color:#7dd3fc;'>NASA: STANDBY</div><div id='gsl-l' style='margin-top:3px;color:#a7f3d0;'>LEAD: STANDBY</div><div style='margin-top:7px;display:grid;grid-template-columns:1fr 1fr;gap:4px;'><button id='b1'>+ NVME</button><button id='b2'>+ NASA</button><button id='b3'>+ LEAD</button><button id='b4'>COMPACT</button></div>";
  document.body.appendChild(box);

  async function pull() {
    try {
      const r = await fetch(API + "/api/telemetry");
      const d = await r.json();
      const lines = Array.of();
      d.shards.forEach(function (s) {
        lines.push("<div>" + s.node + ": " + s.rows + " blk | " + s.leads + " leads</div>");
      });
      document.getElementById("gsl-b").innerHTML = lines.join("");
      document.getElementById("gsl-n").textContent = "NASA: " + d.nasa;
      document.getElementById("gsl-l").textContent = "LEAD: " + d.lead;
    } catch (e) {
      document.getElementById("gsl-st").textContent = "OFFLINE";
    }
  }

  async function go(op) {
    const r = await fetch(API + "/api/exec?op=" + op);
    const j = await r.json();
    document.getElementById("gsl-st").textContent = j.status + " " + j.ms + "ms";
    pull();
  }

  document.getElementById("b1").onclick = function () { go("ingest"); };
  document.getElementById("b2").onclick = function () { go("nasa"); };
  document.getElementById("b3").onclick = function () { go("lead"); };
  document.getElementById("b4").onclick = function () { go("compact"); };
  setInterval(pull, 3000);
  pull();
})();
</script>
</body></html>""".encode()

class H(BaseHTTPRequestHandler):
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

        if self.path.startswith("/api"):
            raw = json.dumps({"port": PORT, "stage": "astra_ai_factory.usda", "layers": 6, "status": "3D_LIVE"}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(raw); return
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(HTML)

ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()

# --- v1069 ADDITIVE 3D SPATIAL LAYER ENDPOINT ---
_orig_mesh_get_1069 = H.do_GET
def _v1069_mesh_get(self):
    if self.path.startswith("/api/v1069/spatial_nodes"):
        import urllib.request
        try:
            data = urllib.request.urlopen("http://localhost:8366/api/v1069/telemetry_bridge", timeout=1.5).read()
        except Exception as e:
            data = f'{{"version":"v1069","status":"fallback","err":"{e}"}}'.encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
    return _orig_mesh_get_1069(self)
H.do_GET = _v1069_mesh_get

# --- v1069 ADDITIVE 3D NODE HUD INJECTOR ---
_orig_mesh_ui_1069 = H.do_GET
def _v1069_mesh_ui_wrap(self):
    if self.path == "/static/v1069_mesh_ui.js":
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("ui1069", str(Path.home() / "projects/GIT-BASH/scripts/v1069_ui_overlays.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        b = mod.MESH_JS_1069.encode()
        self.send_response(200); self.send_header("Content-Type", "application/javascript")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
    if self.path in ("/", "/index.html"):
        orig_w = self.wfile.write
        def _inj_m(data):
            tag = b'<script src="/static/v1069_mesh_ui.js"></script></body>'
            if b'</body>' in data and b'v1069_mesh_ui.js' not in data:
                data = data.replace(b'</body>', tag)
            return orig_w(data)
        self.wfile.write = _inj_m
    return _orig_mesh_ui_1069(self)
H.do_GET = _v1069_mesh_ui_wrap
