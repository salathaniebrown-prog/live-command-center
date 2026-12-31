from pathlib import Path

js_p = Path.home() / "projects/GIT-BASH/mcp-servers/hud.js"
txt = js_p.read_text()

sat_ring_code = """
  // Outer 3D Orbital Satellite Ring (Constellations + Live ISS)
  const cons = (md.sat && md.sat.constellations) ? md.sat.constellations : {};
  const cKeys = Object.keys(cons);
  const sPts = [];
  cKeys.forEach((ck, i) => {
    const a = i / Math.max(1, cKeys.length) * Math.PI * 2 + 0.2;
    const x = Math.cos(a) * 4.9, y = 1.45, z = Math.sin(a) * 4.9;
    const info = cons[ck];
    const isIss = ck === 'iss_live' && info.sample && info.sample[0];
    const r = isIss ? 1.0 : 0.25, g = isIss ? 0.45 : 0.95, b = isIss ? 0.95 : 1.0;
    sPts.push([x, y, z, r, g, b]);
    P.push(x, y, z, r, g, b, isIss ? 18 : 13);
    L.push(0, 2.0, 0, 1, 0.85, 0, 1, x, y, z, r, g, b, 1);
    const s = p2(m, x, y, z);
    if (s) {
      const lbl = isIss
        ? `ISS:${info.sample[0].lat.toFixed(1)},${info.sample[0].lon.toFixed(1)}`
        : `${ck.toUpperCase()}:${info.count || 0}`;
      hits.push({ ...s, lbl, pay: info, path: null });
      htm += `<div class="tag" style="left:${s.sx}px;top:${s.sy}px;color:${isIss?'#ff80df':'#7ef9ff'}">${lbl}</div>`;
    }
  });
  for (let i = 0; i < sPts.length; i++) {
    const a = sPts[i], b = sPts[(i + 1) % sPts.length];
    L.push(a[0], a[1], a[2], a[3], a[4], a[5], 1, b[0], b[1], b[2], b[3], b[4], b[5], 1);
  }
"""

if "Outer 3D Orbital Satellite Ring" not in txt:
    txt = txt.replace("  // Top Spine Node: SOLAR_SPINE", sat_ring_code + "\n  // Top Spine Node: SOLAR_SPINE")
    js_p.write_text(txt)
    print("HUD_SAT_RING_PATCHED")
