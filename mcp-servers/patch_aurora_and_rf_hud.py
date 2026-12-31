from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/rf_proximity_radar.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/rf_proximity_radar.json\n")

# 1. Wire scan_rf_proximity into mesh_3d.py snap() + /api/rf_scan
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "rf_proximity_radar" not in mtxt:
    mtxt = mtxt.replace(
        "from drone_flock_swarm import step_ai_drone_swarm",
        "from drone_flock_swarm import step_ai_drone_swarm\nfrom rf_proximity_radar import scan_rf_proximity",
    )
    mtxt = mtxt.replace(
        '"quorum": compute_byzantine_quorum(),',
        '"quorum": compute_byzantine_quorum(),\n        "rf_radar": scan_rf_proximity(),',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/quorum": return self.send_raw(json.dumps(compute_byzantine_quorum()).encode(), "application/json")',
        'if self.path == "/api/rf_scan": return self.send_raw(json.dumps(scan_rf_proximity()).encode(), "application/json")\n        if self.path == "/api/quorum": return self.send_raw(json.dumps(compute_byzantine_quorum()).encode(), "application/json")',
    )
    m3d.write_text(mtxt)

# 2. Render Polar Aurora Kp Rings & Greensboro 3D RF Radar Blips in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()

aurora_and_rf_gl = """
  // NOAA Planetary Kp Polar Aurora Rings (65°N & 65°S)
  const kpSample = (md.sat && md.sat.constellations && md.sat.constellations.noaa_kp_index && md.sat.constellations.noaa_kp_index.sample)
    ? md.sat.constellations.noaa_kp_index.sample[0] : null;
  const kpVal = kpSample ? Number(kpSample.kp_index || 0) : 0;
  const kpStorm = kpVal >= 5;
  const ar = kpStorm ? 1.0 : 0.1, ag = kpStorm ? 0.25 : 0.98, ab = kpStorm ? 0.45 : 0.62;
  [-65, 65].forEach(aLat => {
    const pA = aLat * Math.PI / 180, yA = Math.sin(pA) * 1.29, rA = Math.cos(pA) * 1.29;
    for (let s = 0; s < 36; s++) {
      const t1 = (s / 36) * Math.PI * 2 + yaw * 0.6, t2 = ((s + 1) / 36) * Math.PI * 2 + yaw * 0.6;
      L.push(Math.cos(t1)*rA, yA, Math.sin(t1)*rA, ar, ag, ab, 1, Math.cos(t2)*rA, yA, Math.sin(t2)*rA, ar, ag, ab, 1);
    }
  });
  if (kpSample) {
    const kpTop = p2(m, 0, 1.32, 0);
    if (kpTop) {
      const kLbl = `KP:${kpVal} (${kpSample.storm_scale || 'G0'})`;
      hits.push({ ...kpTop, lbl: kLbl, pay: kpSample, path: null });
      htm += `<div class="tag" style="left:${kpTop.sx}px;top:${kpTop.sy}px;border-color:${kpStorm?'#ff2a55':'#00ff88'};color:${kpStorm?'#ff2a55':'#00ff88'}">${kLbl}</div>`;
    }
  }

  // 3D RF Proximity Radar Blips Around Greensboro Pin
  const blips = (md.rf_radar && md.rf_radar.blips) ? md.rf_radar.blips : [];
  blips.forEach(b => {
    const bLat = b.lat * Math.PI / 180, bLon = b.lon * Math.PI / 180;
    const bx = Math.cos(bLat)*Math.cos(bLon)*1.28, by = Math.sin(bLat)*1.28, bz = Math.cos(bLat)*Math.sin(bLon)*1.28;
    P.push(bx, by, bz, 1.0, 0.55, 0.0, 9);
    L.push(gx, gy, gz, 1.0, 0.55, 0.0, 1, bx, by, bz, 1.0, 0.55, 0.0, 1);
    const bs = p2(m, bx, by, bz);
    if (bs) {
      const bLbl = `${b.id}:${b.rssi_dbm}dBm`;
      hits.push({ ...bs, lbl: bLbl, pay: b, path: null });
      htm += `<div class="tag" style="left:${bs.sx}px;top:${bs.sy}px;border-color:#ff9100;color:#ff9100">${bLbl}</div>`;
    }
  });
"""

if "NOAA Planetary Kp Polar Aurora Rings" not in jtxt:
    jtxt = jtxt.replace("  // Top Spine Node: SOLAR_SPINE", aurora_and_rf_gl + "\n  // Top Spine Node: SOLAR_SPINE")
    js_p.write_text(jtxt)

print("AURORA_KP_AND_RF_RADAR_PATCHED")
