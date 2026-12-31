from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/five_node_health_matrix.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/five_node_health_matrix.json\n")

# 1. Add GET /api/matrix and snap() integration to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/matrix" not in mtxt:
    mtxt = mtxt.replace(
        "from incident_playbook import execute_containment_playbook",
        "from incident_playbook import execute_containment_playbook\nfrom node_health_matrix import build_health_matrix",
    )
    mtxt = mtxt.replace(
        '"sbom_summary":',
        '"health_matrix": build_health_matrix(),\n        "sbom_summary":',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/sbom":',
        'if self.path == "/api/matrix": return self.send_raw(json.dumps(build_health_matrix()).encode(), "application/json")\n        if self.path == "/api/sbom":',
    )
    m3d.write_text(mtxt)

# 2. Expose get_five_node_matrix in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "get_five_node_matrix" not in gtxt:
    tool = '''
@mcp.tool()
def get_five_node_matrix() -> dict:
    """Compare live CPU%, RSS memory (MB), TCP latency (ms), and heartbeat across Carbon, Astra, Alstra, Neon, and Hydrogen."""
    from node_health_matrix import build_health_matrix
    return build_health_matrix()
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add MATRIX button to hud_3d.html and formatted table view in hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="mtx-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="ctn-go" style="border-color:#ff2a55;color:#ff2a55">CONTAIN</button>',
        '<button id="ctn-go" style="border-color:#ff2a55;color:#ff2a55">CONTAIN</button> <button id="mtx-go" style="border-color:#00f0ff;color:#00f0ff">MATRIX</button>',
    )
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "mtx-go" not in jtxt:
    mtx_js = """
document.getElementById('mtx-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'MATRIX...';
  const r = await fetch('/api/matrix');
  const j = await r.json();
  document.getElementById('tp').textContent = `5NODE_MATRIX (${j.active_nodes})`;
  const lines = ['NODE     | STATUS      | LAT(ms) | CPU%  | MEM(MB) | ENDPOINT'];
  lines.push('---------+-------------+---------+-------+---------+---------------');
  (j.matrix || []).forEach(x => {
    lines.push(`${x.node.padEnd(8)} | ${x.heartbeat.padEnd(11)} | ${String(x.latency_ms).padEnd(7)} | ${String(x.cpu_pct).padEnd(5)} | ${String(x.rss_mb).padEnd(7)} | ${x.endpoint}`);
  });
  document.getElementById('txt').value = lines.join('\\n') + '\\n\\n' + JSON.stringify(j, null, 2);
  st.textContent = `MTX_${j.active_nodes}`;
};
"""
    jtxt = jtxt.replace("function draw()", mtx_js + "\nfunction draw()")
    js_p.write_text(jtxt)

print("HEALTH_MATRIX_WIRED_OK")
