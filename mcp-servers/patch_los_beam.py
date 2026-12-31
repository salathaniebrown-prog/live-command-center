from pathlib import Path

js_p = Path.home() / "projects/GIT-BASH/mcp-servers/hud.js"
txt = js_p.read_text()

los_js = """
    // Greensboro -> ISS Line-of-Sight Acquisition Beam
    const los = md.ground_los || {};
    if (los.visible) {
      L.push(gx, gy, gz, 0.0, 1.0, 0.53, 1, ox, oy, oz, 1.0, 0.85, 0.0, 1);
    }
    const gPin = p2(m, gx, gy, gz);
    if (gPin) {
      const gLbl = `GSO:${los.elevation_deg ?? '--'}°`;
      hits.push({ ...gPin, lbl: gLbl, pay: los, path: null });
      htm += `<div class="tag" style="left:${gPin.sx}px;top:${gPin.sy}px;color:${los.acquired?'#ffd740':'#00ff88'}">${gLbl}</div>`;
    }
"""

if "Greensboro -> ISS Line-of-Sight" not in txt:
    target = "  // Live ISS Ground-Track Projection Pin + Nadir Beam"
    idx = txt.find("  // Vertical Spine Axis")
    if idx != -1:
        txt = txt[:idx] + los_js + "\n" + txt[idx:]
        js_p.write_text(txt)
        print("HUD_LOS_BEAM_PATCHED")
