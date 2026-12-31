from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/five_node_health_matrix.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/five_node_health_matrix.json\n")

# 1. Wire GET /api/matrix and snap() summary in mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "node_health_matrix" not in mtxt:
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

# 2. Expose get_five_node_matrix as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "get_five_node_matrix" not in gtxt:
    tool = '''
@mcp.tool()
def get_five_node_matrix() -> dict:
    """Compare live CPU %, RSS memory MB, TCP latency ms, and heartbeat state across Carbon, Astra, Alstra, Neon, and Hydrogen."""
    from node_health_matrix import build_health_matrix
    return build_health_matrix()
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add MATRIX button + live comparison table overlay in hud_3d.html and hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="mtx-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="ctn-go" style="border-color:#ff2a55;color:#ff2a55">CONTAIN</button>',
        '<button id="ctn-go" style="border-color:#ff2a55;color:#ff2a55">CONTAIN</button> <button id="mtx-go" style="border-color:#00f0ff;color:#00f0ff">5-NODE_MATRIX</button>',
    )
    panel = '<div id="mtx-box" style="display:none;position:fixed;top:120px;left:8px;right:8px;background:#020814eb;border:1px solid #00f0ff88;border-radius:4px;padding:6px;z-index:4;font-size:10px;overflow-x:auto"></div>'
    htxt = htxt.replace('<div id="lbls"></div>', panel + '\n<div id="lbls"></div>')
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "mtx-go" not in jtxt:
    mtx_js = """
let mtxOpen = false;
const mtxBox = document.getElementById('mtx-box');
function renderMatrix(m) {
  if (!m || !m.matrix) return;
  let rows = m.matrix.map(r => `<tr><td>${r.node}</td><td>${r.heartbeat}</td><td>${r.cpu_pct}%</td><td>${r.mem_rss_mb}MB</td><td>${r.latency_ms}ms</td><td>${r.uptime}</td></tr>`).join('');
  mtxBox.innerHTML = `<table style="width:100%;border-collapse:collapse;color:#80deea;text-align:left"><tr style="color:#ffd740;border-bottom:1px solid #00f0ff44"><th>NODE</th><th>HB</th><th>CPU</th><th>MEM</th><th>RTT</th><th>UP</th></tr>${rows}</table>`;
}
document.getElementById('mtx-go').onclick = async () => {
  mtxOpen = !mtxOpen;
  mtxBox.style.display = mtxOpen ? 'block' : 'none';
  if (mtxOpen) {
    const r = await fetch('/api/matrix');
    const j = await r.json();
    renderMatrix(j);
    document.getElementById('tp').textContent = '5-NODE_HEALTH_MATRIX';
    document.getElementById('txt').value = JSON.stringify(j, null, 2);
  }
};
"""
    jtxt = jtxt.replace("function draw()", mtx_js + "\nfunction draw()")
    jtxt = jtxt.replace(
        "  document.getElementById('sj').textContent",
        "  if (mtxOpen && md.health_matrix) renderMatrix(md.health_matrix);\n  document.getElementById('sj').textContent",
    )
    js_p.write_text(jtxt)

print("FIVE_NODE_HEALTH_MATRIX_PATCHED")
