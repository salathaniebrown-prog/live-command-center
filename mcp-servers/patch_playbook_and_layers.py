from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/incident_quarantine_ledger.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/incident_quarantine_ledger.json\n")

# 1. Wire POST /api/contain into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/contain" not in mtxt:
    mtxt = mtxt.replace(
        "from sbom_generator import generate_cyclonedx_sbom, SBOM_OUT",
        "from sbom_generator import generate_cyclonedx_sbom, SBOM_OUT\nfrom incident_playbook import execute_containment_playbook",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/rf_lock":',
        'if self.path == "/api/contain": return self.send_raw(json.dumps(execute_containment_playbook(bool(req.get("email", False)).encode(), "application/json")\n        if self.path == "/api/rf_lock":',
    )
    m3d.write_text(mtxt)

# 2. Expose run_incident_playbook as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "run_incident_playbook" not in gtxt:
    tool = '''
@mcp.tool()
def run_incident_playbook(send_gmail_receipt: bool = False) -> dict:
    """Execute automated ROC containment playbook across unknown RF/LAN entities and CISA KEV matches with BFT Quorum + Ed25519 proof."""
    from incident_playbook import execute_containment_playbook
    return execute_containment_playbook(auto_email=send_gmail_receipt)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add Layer Filter Pills & CONTAIN button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="lyr-bar"' not in htxt:
    lyr_html = '<div id="lyr-bar" style="position:fixed;top:64px;left:8px;display:flex;flex-wrap:wrap;gap:4px;z-index:3"><button class="lyr" data-k="earth" style="border-color:#00ff88;color:#00ff88">EARTH:ON</button><button class="lyr" data-k="sats" style="border-color:#7ef9ff;color:#7ef9ff">SATS:ON</button><button class="lyr" data-k="uavs" style="border-color:#00ffd5;color:#00ffd5">CARS:ON</button><button class="lyr" data-k="rf" style="border-color:#ff9100;color:#ff9100">RF:ON</button><button class="lyr" data-k="cage" style="border-color:#d580ff;color:#d580ff">CAGE:ON</button><button id="ctn-go" style="border-color:#ff2a55;color:#ff2a55">CONTAIN</button></div>'
    htxt = htxt.replace('<div id="lbls"></div>', lyr_html + '\n<div id="lbls"></div>')
    html_p.write_text(htxt)

# 4. Wire Layer toggles & CONTAIN button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "layers" not in jtxt:
    lyr_js = """
const layers = { earth: true, sats: true, uavs: true, rf: true, cage: true };
document.querySelectorAll('.lyr').forEach(btn => {
  btn.onclick = () => {
    const k = btn.dataset.k;
    layers[k] = !layers[k];
    btn.textContent = `${k.toUpperCase()}:${layers[k] ? 'ON' : 'OFF'}`;
    btn.style.opacity = layers[k] ? '1.0' : '0.45';
  };
});
document.getElementById('ctn-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'CONTAINING...';
  const j = await api('/api/contain', { email: false });
  document.getElementById('tp').textContent = 'ROC_INCIDENT_PLAYBOOK';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `ACT_${j.actions_count ?? 0}`;
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", lyr_js + "\nfunction draw()")
    jtxt = jtxt.replace("  if (earthReady) {", "  if (earthReady && layers.earth) {")
    jtxt = jtxt.replace("  // Outer 3D Orbital Satellite Ring (Constellations + Live ISS)", "  // Outer 3D Orbital Satellite Ring (Constellations + Live ISS)\n  if (layers.sats) {")
    jtxt = jtxt.replace("  // Giant Outer Alstra Super-Mesh Geodesic Cage (Radius 6.4)", "  }\n  // Giant Outer Alstra Super-Mesh Geodesic Cage (Radius 6.4)\n  if (layers.cage) {")
    jtxt = jtxt.replace("  // 3D Flying Car Wireframe Vehicles (Chassis + Cabin + 4 Ducted Rotor Wheels)", "  }\n  // 3D Flying Car Wireframe Vehicles (Chassis + Cabin + 4 Ducted Rotor Wheels)\n  if (layers.uavs) {")
    jtxt = jtxt.replace("  // 3D RF Proximity Radar Blips Around Greensboro Pin", "  }\n  // 3D RF Proximity Radar Blips Around Greensboro Pin\n  if (layers.rf) {")
    jtxt = jtxt.replace("  // Top Spine Node: SOLAR_SPINE", "  }\n  // Top Spine Node: SOLAR_SPINE")
    js_p.write_text(jtxt)

print("PLAYBOOK_AND_3D_LAYER_SELECTOR_PTCHED")
