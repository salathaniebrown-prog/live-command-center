#!/usr/bin/env python3
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8415

HTML_HEAD = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>EARTH CHROME :8415</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#020617;color:#e2e8f0;font-family:monospace;overflow:hidden;touch-action:none}
#wrap{position:fixed;inset:0;cursor:grab}
.hud{position:fixed;top:10px;left:10px;right:10px;z-index:20;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;pointer-events:none}
.card{pointer-events:auto;background:rgba(5,14,28,.92);border:1px solid #38bdf8;border-radius:5px;padding:8px 10px;max-width:390px;font-size:10.5px}
.b-bg{height:6px;background:#0f172a;border-radius:3px;margin:3px 0 5px}
.b-fill{height:100%;border-radius:3px}
#insp{position:fixed;left:10px;bottom:52px;z-index:25;background:rgba(4,12,24,.95);border:1px solid #22c55e;border-radius:5px;padding:8px 10px;max-width:380px;font-size:10.5px}
.pbtn{cursor:pointer;background:#0f172a;color:#e2e8f0;border:1px solid #38bdf8;border-radius:3px;padding:2px 6px;font:700 10px monospace;margin:4px 4px 0 0}
.bot{position:fixed;bottom:10px;left:10px;right:10px;z-index:20;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;background:rgba(5,14,28,.94);border:1px solid #22c55e;border-radius:5px;padding:6px 10px;font-size:10.5px}
.lnk{text-decoration:none;color:#020617;background:#38bdf8;font-weight:700;padding:2px 7px;border-radius:3px;margin-left:4px}
</style>
<script src="https://cloudflare.com"></script>
</head><body><div id="wrap"></div>
<div class="hud">
  <div class="card"><b style="color:#38bdf8">PIPELINE // PC -> DATACENTER</b><br>DCGM (:9400) + PDU 415V -> Prometheus -> Run:ai (91.8% Util)</div>
  <div class="card"><b style="color:#fbbf24">FINOPS ROI: $14.80/hr vs $360.99/hr ($3.03M/yr saved)</b>
    <div class="b-bg"><div class="b-fill" style="width:92%;background:#22c55e"></div></div>
    <div class="b-bg"><div class="b-fill" style="width:35%;background:#f59e0b"></div></div>
  </div>
</div>
<div id="insp"><b id="pt" style="color:#22c55e">DRAG GLOBE OR TAP PIN</b><div id="pb">Select a datacenter pin below.</div><div id="btns"></div></div>
<div class="bot">
  <div><b>4 WORKFLOWS:</b> GIT-BASH · ASTRA · ALSTRA · EAGLE-EYES
    <a class="lnk" href="http://localhost:8321/">[:8321]</a>
    <a class="lnk" style="background:#a855f7;color:#fff" href="http://localhost:8325/">[:8325]</a>
  </div>
  <div id="ml" style="color:#7ef9ff">EARTH CHROME :8415</div>
</div>
"""
HTML_SCRIPT = """<script>
const SITES = Array.of(
  {id:"DC-01",name:"xAI Colossus H100",lat:35.05,lon:-90.05,c:0x00f0ff,h:"#00f0ff",hw:"Liquid H100 Supercluster | 3.2Tb/s",roi:"$6.40/hr vs $180.50/hr Cloud"},
  {id:"DC-02",name:"InWin Winbot TR96 Lab",lat:36.07,lon:-79.79,c:0xa855f7,h:"#a855f7",hw:"96C Threadripper + NVIDIA RTX",roi:"$2.10/hr vs $42.00/hr Cloud"},
  {id:"DC-03",name:"Eagle Eyes Fly Power DC",lat:36.12,lon:-79.85,c:0x22c55e,h:"#22c55e",hw:"Unified H100 + TR96 + RTX + Sat/Crypto",roi:"$6.30/hr vs $138.49/hr Cloud"},
  {id:"DC-BETA",name:"Piedmont-East DWDM",lat:35.99,lon:-78.90,c:0xf59e0b,h:"#f59e0b",hw:"3,000-Strand DWDM RACK-33..64",roi:"Zero Egress | OSNR 34.2 dB"}
);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(45, innerWidth/innerHeight, 0.1, 100);
cam.position.set(0, 1.3, 6);
const ren = new THREE.WebGLRenderer({antialias:true});
ren.setSize(innerWidth, innerHeight);
ren.setPixelRatio(1.0);
document.getElementById("wrap").appendChild(ren.domElement);

scene.add(new THREE.AmbientLight(0x38bdf8, 0.65));
const kl = new THREE.DirectionalLight(0xffffff, 1.6); kl.position.set(6,5,7); scene.add(kl);
const grp = new THREE.Group();
grp.add(new THREE.Mesh(new THREE.SphereGeometry(1.75,40,40), new THREE.MeshStandardMaterial({color:0xdbeafe,metalness:0.93,roughness:0.15,emissive:0x082f49,emissiveIntensity:0.45})));
grp.add(new THREE.Mesh(new THREE.SphereGeometry(1.78,20,16), new THREE.MeshBasicMaterial({color:0x38bdf8,wireframe:true,transparent:true,opacity:0.28})));

function toVec(lat,lon,r){
  const p=(90-lat)*Math.PI/180, t=(lon+180)*Math.PI/180;
  return new THREE.Vector3(-r*Math.sin(p)*Math.cos(t), r*Math.cos(p), r*Math.sin(p)*Math.sin(t));
}
const pins = Array.of(), bw = document.getElementById("btns");
let ry = -0.25, rx = 0.25, spin = true, drag = false, moved = false, px = 0, py = 0;

function pick(s){
  document.getElementById("pt").style.color = s.h;
  document.getElementById("pt").textContent = `[${s.id}] ${s.name}`;
  document.getElementById("pb").textContent = `${s.hw} | ${s.roi}`;
  ry = -((s.lon+90)*Math.PI/180); rx = (s.lat-20)*Math.PI/320; spin = false;
}
SITES.forEach(s => {
  const m = new THREE.Mesh(new THREE.SphereGeometry(0.09,12,12), new THREE.MeshBasicMaterial({color:s.c}));
  m.position.copy(toVec(s.lat,s.lon,1.84)); m.userData = {site:s};
  grp.add(m); pins.push(m);
  const b = document.createElement("button"); b.className="pbtn"; b.style.borderColor=s.h; b.textContent=s.id;
  b.onclick = () => pick(s); bw.appendChild(b);
});
scene.add(grp);

const el = ren.domElement;
el.addEventListener("pointerdown", e => { drag=true; moved=false; px=e.clientX; py=e.clientY; });
addEventListener("pointermove", e => {
  if(!drag) return;
  const dx=e.clientX-px, dy=e.clientY-py;
  if(Math.abs(dx)+Math.abs(dy)>4){ moved=true; spin=false; }
  ry += dx*0.007; rx = Math.max(-1.2, Math.min(1.2, rx+dy*0.007)); px=e.clientX; py=e.clientY;
});
addEventListener("pointerup", e => {
  if(drag && !moved){
    const r = el.getBoundingClientRect();
    const rc = new THREE.Raycaster();
    rc.setFromCamera(new THREE.Vector2(((e.clientX-r.left)/r.width)*2-1, -((e.clientY-r.top)/r.height)*2+1), cam);
    const h = rc.intersectObjects(pins, false);
    if(h.length>0) pick(h.at(0).object.userData.site);
  }
  drag = false;
});
el.addEventListener("wheel", e => { e.preventDefault(); cam.position.z = Math.max(3.2, Math.min(10, cam.position.z+e.deltaY*0.004)); }, {passive:false});

(function loop(){
  requestAnimationFrame(loop);
  if(spin) ry += 0.0025;
  grp.rotation.y += (ry - grp.rotation.y)*0.12;
  grp.rotation.x += (rx - grp.rotation.x)*0.12;
  ren.render(scene, cam);
})();
</script><script src="http://localhost:3001/static/v997_top_nav_bar.js" defer></script>
</body></html>"""

class ReuseServer(ThreadingHTTPServer):
    allow_reuse_address = True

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
        body = (HTML_HEAD + HTML_SCRIPT).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ReuseServer(("127.0.0.1", PORT), Handler).serve_forever()
