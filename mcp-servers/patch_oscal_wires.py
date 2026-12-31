from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/alstra_astra_oscal_bundle.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/alstra_astra_oscal_bundle.json\n")

# 1. Add GET /api/export_oscal to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/export_oscal" not in mtxt:
    mtxt = mtxt.replace(
        "from alstra_astra_roc import run_defensive_hardening_audit",
        "from alstra_astra_roc import run_defensive_hardening_audit\nfrom oscal_exporter import generate_oscal_package",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/roc":',
        'if self.path == "/api/export_oscal": return self.send_raw(json.dumps(generate_oscal_package()).encode(), "application/json")\n        if self.path == "/api/roc":',
    )
    m3d.write_text(mtxt)

# 2. Add MCP tool to git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "export_oscal_compliance_package" not in gtxt:
    tool = '''
@mcp.tool()
def export_oscal_compliance_package() -> dict:
    """Generate and Ed25519-sign a NIST OSCAL v1.1.2 SSP + POA&M JSON package covering all 546 inherited controls."""
    from oscal_exporter import generate_oscal_package
    pkg = generate_oscal_package()
    return {
        "oscal_version": pkg["oscal-version"],
        "summary": pkg["plan-of-action-and-milestones"]["summary"],
        "oscal_bundle_sha256": pkg["oscal_bundle_sha256"],
        "ed25519_pub_fingerprint": pkg["ed25519_pub_fingerprint"],
    }
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add OSCAL export button to hud_3d.html and handler in hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="oscal-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="ci-go" style="border-color:#00ff88;color:#00ff88">GH_CI</button>',
        '<button id="ci-go" style="border-color:#00ff88;color:#00ff88">GH_CI</button> <button id="oscal-go" style="border-color:#ffd740;color:#ffd740">OSCAL</button>',
    )
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "oscal-go" not in jtxt:
    btn = """
document.getElementById('oscal-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'OSCAL_GEN...';
  const r = await fetch('/api/export_oscal');
  const j = await r.json();
  const sum = j['plan-of-action-and-milestones']?.summary || {};
  document.getElementById('tp').textContent = 'NIST_OSCAL_1.1.2_SSP_POAM';
  document.getElementById('txt').value = JSON.stringify(sum, null, 2);
  st.textContent = `OSCAL_${sum.total_controls_exported || 546}`;
};
"""
    jtxt = jtxt.replace("function draw()", btn + "\nfunction draw()")
    js_p.write_text(jtxt)

print("OSCAL_EXPORTER_WIRED_OK")
