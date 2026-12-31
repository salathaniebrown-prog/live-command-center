from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add FLOCK:ISS / GSO / FREE toggle pill to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="flk"' not in htxt:
    htxt = htxt.replace(
        '<button class="pill" id="lk">ORBIT:FREE</button>',
        '<button class="pill" id="lk">ORBIT:FREE</button> <button class="pill" id="flk" style="pointer-events:auto;cursor:pointer;border-color:#ff80df;color:#ff80df">SAT_VIEW:ISS</button>',
    )
    html_p.write_text(htxt)

# 2. Add high-density Google-Satellite style 10° graticule, terminator, ALSTRA_OUTBOX orbital node, and camera flocking sync in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()

flock_ctrl = """
let flockMode = 'ISS_NADIR';
const flkBtn = document.getElementById('flk');
flkBtn.onclick = async () => {
  flockMode = flockMode === 'ISS_NADIR' ? 'GREENSBORO_NADIR' : (flockMode === 'GREENSBORO_NADIR' ? 'FREE' : 'ISS_NADIR');
  flkBtn.textContent = flockMode === 'FREE' ? 'SAT_VIEW:FREE' : `SAT_VIEW:${flockMode.split('_')[0]}`;
  const res = await api('/api/flock_cam', { mode: flockMode === 'FREE' ? 'FREE' : 'SAT_FLOCK_LOCK', target: flockMode });
  if (flockMode !== 'FREE') { yaw = res.yaw; pitch = res.pitch; zoom = res.zoom; locked = true; updLk(); }
};
"""

outbox_and_globe = """
  // High-Density 10° Satellite Earth Graticule + Equatorial & Tropic Rings
  const R_E = 1.25;
  for (let lat = -80; lat <= 80; lat += 10) {
    const phi = lat * Math.PI / 180, y = Math.sin(phi) * R_E, r = Math.cos(phi) * R_E;
    const isEq = lat === 0, isTrop = Math.abs(lat) === 20;
    const cr = isEq ? 0.0 : 0.02, cg = isEq ? 0.95 : (isTrop ? 0.65 : 0.42), cb = isEq ? 0.85 : 0.72;
    for (let s = 0; s < 36; s++) {
      const t1 = (s / 36) * Math.PI * 2, t2 = ((s + 1) / 36) * Math.PI * 2;
      L.push(Math.cos(t1)*r, y, Math.sin(t1)*r, cr, cg, cb, 1, Math.cos(t2)*r, y, Math.sin(t2)*r, cr, cg, cb, 1);
    }
  }
  for (let lon = 0; lon < 180; lon += 10) {
    const th = lon * Math.PI / 180;
    const isPrime = lon === 0 || lon === 90;
    const cg = isPrime ? 0.72 : 0.36, cb = isPrime ? 0.92 : 0.62;
    for (let s = 0; s < 36; s++) {
      const p1 = (s / 36) * Math.PI * 2, p2 = ((s + 1) / 36) * Math.PI * 2;
      const x1 = Math.cos(p1)*R_E*Math.cos(th), y1 = Math.sin(p1)*R_E, z1 = Math.cos(p1)*R_E*Math.sin(th);
      const x2 = Math.cos(p2)*R_E*Math.cos(th), y2 = Math.sin(p2)*R_E, z2 = Math.cos(p2)*R_E*Math.sin(th);
      L.push(x1, y1, z1, 0.02, cg, cb, 1, x2, y2, z2, 0.02, cg, cb, 1);
    }
  }
  // 3D ALSTRA_OUTBOX Orbital Node (Lights Up Bright Magenta-Gold When alstra-core:8090 Responds)
  const hasOutbox = md.alstra_outbox && md.alstra_outbox.epoch;
  const obAge = hasOutbox ? (Math.floor(Date.now()/1000) - md.alstra_outbox.epoch) : 9999;
  const obFresh = hasOutbox && obAge < 120;
  const obA = yaw * 0.5 + 1.1;
  const obX = Math.cos(obA) * 3.1, obY = 0.25, obZ = Math.sin(obA) * 3.1;
  P.push(obX, obY, obZ, obFresh ? 1.0 : 0.85, obFresh ? 0.9 : 0.35, obFresh ? 0.1 : 1.0, obFresh ? 22 : 15);
  L.push(0, 0, 0, 0.85, 0.35, 1.0, 1, obX, obY, obZ, 1.0, 0.85, 0.1, 1);
  const obScr = p2(m, obX, obY, obZ);
  if (obScr) {
    const obLbl = obFresh ? 'ALSTRA_OUTBOX:ACTIVE' : 'ALSTRA_OUTBOX';
    hits.push({ ...obScr, lbl: obLbl, pay: md.alstra_outbox || {}, path: null });
    htm += `<div class="tag" style="left:${obScr.sx}px;top:${obScr.sy}px;border-color:${obFresh?'#ffd740':'#d580ff'};color:${obFresh?'#ffd740':'#d580ff'}">${obLbl}</div>`;
  }
"""

if "flockMode" not in jtxt:
    jtxt = jtxt.replace("lkBtn.onclick = () => { locked = !locked; updLk(); syncCam(); };", "lkBtn.onclick = () => { locked = !locked; updLk(); syncCam(); };\n" + flock_ctrl)
    start_idx = jtxt.find("  // 3D WebGL Earth Wireframe Sphere")
    end_idx = jtxt.find("  // Greensboro Home Ground Pin")
    if start_idx != -1 and end_idx != -1:
        jtxt = jtxt[:start_idx] + outbox_and_globe + "\n" + jtxt[end_idx:]
    jtxt = jtxt.replace(
        "  if (md.orbit && (!camInit || md.orbit.locked)) {",
        "  if (md.flock_cam && md.flock_cam.mode === 'SAT_FLOCK_LOCK' && flockMode !== 'FREE') { yaw = md.flock_cam.yaw; pitch = md.flock_cam.pitch; zoom = md.flock_cam.zoom; } else if (md.orbit && (!camInit || md.orbit.locked)) {",
    )
    js_p.write_text(jtxt)
    print("HUD_SAT_VIEW_AND_ALSTRA_OUTBOX_PATCHED")
