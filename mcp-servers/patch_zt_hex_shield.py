from pathlib import Path

js_p = Path.home() / "projects/GIT-BASH/mcp-servers/hud.js"
txt = js_p.read_text()

shield_code = """
  // 3D Zero-Trust & CISA KEV Hexagonal Orbital Shield Dome (Radius 1.54)
  const kevHits = (md.roc_posture && md.roc_posture.local_kev_matches) ? md.roc_posture.local_kev_matches.length : 0;
  const rfAlert = Boolean(md.rf_guard && md.rf_guard.anomaly_detected);
  const threatHigh = kevHits > 0 || rfAlert;
  const ztPulse = 0.5 + 0.5 * Math.sin(Date.now() * (threatHigh ? 0.012 : 0.0035));
  const sr = threatHigh ? 1.0 : 0.0;
  const sg = threatHigh ? (0.14 + ztPulse * 0.25) : (0.85 + ztPulse * 0.15);
  const sb = threatHigh ? 0.28 : (0.65 + ztPulse * 0.35);
  const R_SH = 1.54 + (threatHigh ? ztPulse * 0.04 : 0.01);

  const hexRings = [-52, -26, 0, 26, 52];
  const ringVerts = [];
  hexRings.forEach((latDeg, rIdx) => {
    const phi = latDeg * Math.PI / 180;
    const yH = Math.sin(phi) * R_SH, rH = Math.cos(phi) * R_SH;
    const phaseOff = (rIdx % 2) * (Math.PI / 12) + yaw * 0.35;
    const row = [];
    for (let k = 0; k < 12; k++) {
      const th = (k / 12) * Math.PI * 2 + phaseOff;
      row.push([Math.cos(th) * rH, yH, Math.sin(th) * rH]);
    }
    ringVerts.push(row);
    for (let k = 0; k < 12; k++) {
      const a = row[k], b = row[(k + 1) % 12];
      L.push(a[0], a[1], a[2], sr, sg, sb, 1, b[0], b[1], b[2], sr, sg, sb, 1);
    }
  });
  for (let rIdx = 0; rIdx < ringVerts.length - 1; rIdx++) {
    const rA = ringVerts[rIdx], rB = ringVerts[rIdx + 1];
    for (let k = 0; k < 12; k++) {
      const a = rA[k], b1 = rB[k], b2 = rB[(k + (rIdx % 2 === 0 ? 11 : 1)) % 12];
      L.push(a[0], a[1], a[2], sr, sg, sb, 1, b1[0], b1[1], b1[2], sr, sg, sb, 1);
      L.push(a[0], a[1], a[2], sr, sg, sb, 1, b2[0], b2[1], b2[2], sr, sg, sb, 1);
    }
  }
  const shNode = p2(m, 0, -1.54, 0);
  if (shNode) {
    const shLbl = threatHigh ? `ZT_SHIELD:ALERT(KEV:${kevHits})` : 'ZT_SHIELD:OPTIMAL';
    hits.push({ ...shNode, lbl: shLbl, pay: md.roc_posture || {}, path: null });
    htm += `<div class="tag" style="left:${shNode.sx}px;top:${shNode.sy}px;border-color:${threatHigh?'#ff2a55':'#00ff9d'};color:${threatHigh?'#ff2a55':'#00ff9d'}">${shLbl}</div>`;
  }
"""

if "3D Zero-Trust & CISA KEV Hexagonal Orbital Shield Dome" not in txt:
    txt = txt.replace("  // Live Pulsing BFT Quorum Ring", shield_code + "\n  // Live Pulsing BFT Quorum Ring")
    js_p.write_text(txt)
    print("ZT_HEX_SHIELD_PATCHED_OK")
