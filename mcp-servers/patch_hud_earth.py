from pathlib import Path

js_p = Path.home() / "projects/GIT-BASH/mcp-servers/hud.js"
txt = js_p.read_text()

earth_code = """
  // 3D WebGL Earth Wireframe Sphere & Real-Time ISS Ground Track Projection
  const R_E = 1.25;
  for (let lat = -60; lat <= 60; lat += 30) {
    const phi = lat * Math.PI / 180, y = Math.sin(phi) * R_E, r = Math.cos(phi) * R_E;
    for (let s = 0; s < 24; s++) {
      const t1 = (s / 24) * Math.PI * 2, t2 = ((s + 1) / 24) * Math.PI * 2;
      L.push(Math.cos(t1)*r, y, Math.sin(t1)*r, 0.0, 0.45, 0.75, 1, Math.cos(t2)*r, y, Math.sin(t2)*r, 0.0, 0.45, 0.75, 1);
    }
  }
  for (let lon = 0; lon < 180; lon += 30) {
    const th = lon * Math.PI / 180;
    for (let s = 0; s < 24; s++) {
      const p1 = (s / 24) * Math.PI * 2, p2 = ((s + 1) / 24) * Math.PI * 2;
      const x1 = Math.cos(p1)*R_E*Math.cos(th), y1 = Math.sin(p1)*R_E, z1 = Math.cos(p1)*R_E*Math.sin(th);
      const x2 = Math.cos(p2)*R_E*Math.cos(th), y2 = Math.sin(p2)*R_E, z2 = Math.cos(p2)*R_E*Math.sin(th);
      L.push(x1, y1, z1, 0.0, 0.35, 0.65, 1, x2, y2, z2, 0.0, 0.35, 0.65, 1);
    }
  }
  // Greensboro Home Ground Pin (36.0726N, -79.7920W)
  const gLat = 36.0726 * Math.PI / 180, gLon = -79.7920 * Math.PI / 180;
  const gx = Math.cos(gLat)*Math.cos(gLon)*R_E, gy = Math.sin(gLat)*R_E, gz = Math.cos(gLat)*Math.sin(gLon)*R_E;
  P.push(gx, gy, gz, 0.0, 1.0, 0.53, 12);

  // Live ISS Ground-Track Projection Pin + Nadir Beam
  const issData = (md.sat && md.sat.constellations && md.sat.constellations.iss_live && md.sat.constellations.iss_live.sample)
    ? md.sat.constellations.iss_live.sample[0] : null;
  if (issData && typeof issData.lat === 'number') {
    const iLat = issData.lat * Math.PI / 180, iLon = issData.lon * Math.PI / 180;
    const ix = Math.cos(iLat)*Math.cos(iLon)*R_E, iy = Math.sin(iLat)*R_E, iz = Math.cos(iLat)*Math.sin(iLon)*R_E;
    const ox = Math.cos(iLat)*Math.cos(iLon)*1.65, oy = Math.sin(iLat)*1.65, oz = Math.cos(iLat)*Math.sin(iLon)*1.65;
    P.push(ix, iy, iz, 1.0, 0.3, 0.85, 13, ox, oy, oz, 1.0, 0.5, 0.95, 16);
    L.push(ix, iy, iz, 1.0, 0.3, 0.85, 1, ox, oy, oz, 1.0, 0.5, 0.95, 1);
    const spIss = p2(m, ox, oy, oz);
    if (spIss) {
      const lbl = `ISS_NADIR:${issData.lat.toFixed(1)},${issData.lon.toFixed(1)}`;
      hits.push({ ...spIss, lbl, pay: issData, path: null });
      htm += `<div class="tag" style="left:${spIss.sx}px;top:${spIss.sy}px;color:#ff80df">${lbl}</div>`;
    }
  }
"""

if "3D WebGL Earth Wireframe Sphere" not in txt:
    txt = txt.replace("  // Vertical Spine Axis", earth_code + "\n  // Vertical Spine Axis")
    js_p.write_text(txt)
    print("HUD_EARTH_WIREFRAME_PATCHED")
