from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/alstra_astra_sbom.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/alstra_astra_sbom.json\n")

# 1. Wire GET /api/sbom into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/sbom" not in mtxt:
    mtxt = mtxt.replace(
        "from kev_daily_diff import run_kev_daily_diff",
        "from kev_daily_diff import run_kev_daily_diff\nfrom sbom_generator import generate_cyclonedx_sbom, SBOM_OUT",
    )
    mtxt = mtxt.replace(
        '"gh_ci": fetch_gh_actions_runs(),',
        '"gh_ci": fetch_gh_actions_runs(),\n        "sbom_summary": json.loads(SBOM_OUT.read_text(errors="ignore")).get("summary", {}) if SBOM_OUT.exists() else {},',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/kev_diff":',
        'if self.path == "/api/sbom": return self.send_raw(json.dumps(generate_cyclonedx_sbom()).encode(), "application/json")\n        if self.path == "/api/kev_diff":',
    )
    m3d.write_text(mtxt)

# 2. Expose generate_sbom_inventory in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "generate_sbom_inventory" not in gtxt:
    tool = '''
@mcp.tool()
def generate_sbom_inventory() -> dict:
    """Scan Python and Termux packages into a signed CycloneDX 1.5 SBOM JSON cross-referenced against CISA KEV."""
    from sbom_generator import generate_cyclonedx_sbom
    s = generate_cyclonedx_sbom()
    return {"bomFormat": s["bomFormat"], "specVersion": s["specVersion"], "summary": s["summary"], "sbom_sha256": s["sbom_sha256"]}
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add Unified System Telemetry Summary Strip + SBOM button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="uni-strip"' not in htxt:
    strip_html = '<div id="uni-strip" style="position:fixed;top:36px;left:8px;right:8px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px;z-index:3;pointer-events:none"><div class="pill" id="u-sat">SATS:0</div><div class="pill" id="u-uav">UAVS:3</div><div class="pill" id="u-sbom">SBOM:SYNC</div><div class="pill" id="u-mcp">MCP:16_TOOLS</div></div>'
    htxt = htxt.replace('<div id="lbls"></div>', strip_html + '\n<div id="lbls"></div>')
    htxt = htxt.replace(
        '<button id="kev-go" style="border-color:#ff2a55;color:#ff2a55">KEV_FIND</button>',
        '<button id="kev-go" style="border-color:#ff2a55;color:#ff2a55">KEV_FIND</button> <button id="sbom-go" style="border-color:#7ef9ff;color:#7ef9ff">SBOM</button>',
    )
    html_p.write_text(htxt)

# 4. Update Unified Telemetry Strip + SBOM button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "u-sat" not in jtxt:
    sbom_btn = """
document.getElementById('sbom-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'SBOM_SCAN...';
  const r = await fetch('/api/sbom');
  const j = await r.json();
  document.getElementById('tp').textContent = 'CYCLONEDX_1.5_SBOM';
  document.getElementById('txt').value = JSON.stringify(j.summary || {}, null, 2);
  st.textContent = `SBOM_${j.summary?.total_components ?? 0}`;
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", sbom_btn + "\nfunction draw()")

    uni_upd = """
  if (md.sat) document.getElementById('u-sat').textContent = `SATS:${md.sat.total_tracked_satellites || 0}`;
  if (md.drone_swarm) document.getElementById('u-uav').textContent = `CAR_UAVS:${md.drone_swarm.active_uavs || 0}`;
  if (md.sbom_summary && md.sbom_summary.total_components) {
    document.getElementById('u-sbom').textContent = `SBOM:${md.sbom_summary.total_components}(KEV:${md.sbom_summary.kev_exposure_count || 0})`;
  }
"""
    jtxt = jtxt.replace("  document.getElementById('sj').textContent", uni_upd + "\n  document.getElementById('sj').textContent")
    js_p.write_text(jtxt)

print("SBOM_AND_UNIFIED_PANEL_PATCHED")
