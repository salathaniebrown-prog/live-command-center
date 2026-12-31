from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Include rf_guard in mesh_3d.py snap()
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if '"rf_guard":' not in mtxt:
    mtxt = mtxt.replace(
        '"rf_radar": scan_rf_proximity(),',
        '"rf_radar": scan_rf_proximity(),\n        "rf_guard": evaluate_rf_anomalies(False),',
    )
    m3d.write_text(mtxt)

# 2. Add BFT_QUORUM and RF_GUARD pills to top HUD bar in hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="bft-pill"' not in htxt:
    htxt = htxt.replace(
        '<div class="pill" id="sj">JSONS:0</div>',
        '<div class="pill" id="bft-pill" style="border-color:#00ff88;color:#00ff88">BFT:SYNC</div> <div class="pill" id="rf-pill" style="border-color:#00ff88;color:#00ff88">RF:CLEAR</div> <div class="pill" id="sj">JSONS:0</div>',
    )
    html_p.write_text(htxt)

# 3. Update BFT_QUORUM and RF_GUARD badges dynamically in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "bft-pill" not in jtxt:
    badge_js = """
  if (md.quorum) {
    const bp = document.getElementById('bft-pill');
    bp.textContent = `BFT:${md.quorum.yes_votes}/${md.quorum.total_voters}`;
    bp.style.borderColor = md.quorum.quorum_reached ? '#00ff88' : '#ff2a55';
    bp.style.color = md.quorum.quorum_reached ? '#00ff88' : '#ff2a55';
  }
  if (md.rf_guard) {
    const rp = document.getElementById('rf-pill');
    const anom = md.rf_guard.anomaly_detected;
    rp.textContent = anom ? `RF:ALERT(${md.rf_guard.unknown_count})` : `RF:CLEAR(${(md.rf_radar&&md.rf_radar.blip_count)||0})`;
    rp.style.borderColor = anom ? '#ff2a55' : '#00ff88';
    rp.style.color = anom ? '#ff2a55' : '#00ff88';
  }
"""
    jtxt = jtxt.replace("  document.getElementById('sj').textContent", badge_js + "\n  document.getElementById('sj').textContent")
    js_p.write_text(jtxt)

print("TOP_HUD_BADGES_PATCHED")
