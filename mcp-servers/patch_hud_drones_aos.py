from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Wire drone_swarm into mesh_3d.py snap() + /api/drone_cmd POST route
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "drone_flock_swarm" not in mtxt:
    mtxt = mtxt.replace(
        "from stack_doctor import run_full_doctor",
        "from stack_doctor import run_full_doctor\nfrom drone_flock_swarm import step_ai_drone_swarm",
    )
    mtxt = mtxt.replace(
        '"ground_los": compute_greensboro_los(),',
        '"ground_los": compute_greensboro_los(),\n        "drone_swarm": step_ai_drone_swarm(),',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/flock_cam": return self.send_raw(json.dumps(compute_flock_state(req)).encode(), "application/json")',
        'if self.path == "/api/drone_cmd": return self.send_raw(json.dumps(step_ai_drone_swarm(req.get("mode", "ORBIT_PATROL"))).encode(), "application/json")\n        if self.path == "/api/flock_cam": return self.send_raw(json.dumps(compute_flock_state(req)).encode(), "application/json")',
    )
    m3d.write_text(mtxt)

# 2. Add AOS Pass Countdown badge to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="aos"' not in htxt:
    htxt = htxt.replace(
        '<div class="pill" id="sol">SOLAR:SYNC</div>',
        '<div class="pill" id="sol">SOLAR:SYNC</div> <div class="pill" id="aos" style="border-color:#ffd740;color:#ffd740">AOS:--</div>',
    )
    html_p.write_text(htxt)

# 3. Render 3D AI Drone Swarm ring above Greensboro + update AOS countdown in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "drone_swarm" not in jtxt:
    drone_gl = """
  // 3D AI Drone Swarm Mesh Ring Hovering Above Greensboro Pin
  const uavs = (md.drone_swarm && md.drone_swarm.drones) ? md.drone_swarm.drones : [];
  const uPts = [];
  uavs.forEach((u, idx) => {
    const uLat = u.lat * Math.PI / 180, uLon = u.lon * Math.PI / 180;
    const altR = 1.38 + (idx * 0.02);
    const ux = Math.cos(uLat)*Math.cos(uLon)*altR, uy = Math.sin(uLat)*altR, uz = Math.cos(uLat)*Math.sin(uLon)*altR;
    uPts.push([ux, uy, uz]);
    P.push(ux, uy, uz, 0.0, 1.0, 0.85, 13);
    L.push(gx, gy, gz, 0.0, 1.0, 0.85, 1, ux, uy, uz, 0.0, 1.0, 0.85, 1);
    const us = p2(m, ux, uy, uz);
    if (us) {
      const uLbl = `${u.id.replace('GSO-','')}:${u.battery_pct}%`;
      hits.push({ ...us, lbl: uLbl, pay: u, path: null });
      htm += `<div class="tag" style="left:${us.sx}px;top:${us.sy}px;border-color:#00ffd5;color:#00ffd5">${uLbl}</div>`;
    }
  });
  for (let i = 0; i < uPts.length; i++) {
    const a = uPts[i], b = uPts[(i + 1) % uPts.length];
    L.push(a[0], a[1], a[2], 0.0, 1.0, 0.85, 1, b[0], b[1], b[2], 0.0, 1.0, 0.85, 1);
  }
"""
    jtxt = jtxt.replace("  // Top Spine Node: SOLAR_SPINE", drone_gl + "\n  // Top Spine Node: SOLAR_SPINE")

    aos_upd = """
  if (md.ground_los && md.ground_los.next_passes_24h && md.ground_los.next_passes_24h[0]) {
    const np = md.ground_los.next_passes_24h[0];
    const mins = Math.max(0, Math.round((np.aos_epoch - Math.floor(Date.now()/1000)) / 60));
    document.getElementById('aos').textContent = `AOS:${np.satellite.split(' ')[0]} ${mins}m (${np.max_el}°)`;
  }
"""
    jtxt = jtxt.replace("  document.getElementById('sj').textContent", aos_upd + "\n  document.getElementById('sj').textContent")
    js_p.write_text(jtxt)

print("HUD_DRONES_AND_AOS_PATCHED")
