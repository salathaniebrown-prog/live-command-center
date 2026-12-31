from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add heal_all_modules() to code_transfer_mesh.py
ctm = base / "code_transfer_mesh.py"
ctxt = ctm.read_text()
if "def heal_all_modules" not in ctxt:
    fn = '''
def heal_all_modules() -> dict:
    for f in sorted(BASE.glob("*.py")):
        repair_code_endings(str(f))
    return run_self_correcting_breakdown()
'''
    ctm.write_text(ctxt.replace('if __name__ == "__main__":', fn + '\nif __name__ == "__main__":'))

# 2. Wire POST /api/code_autofix and GET /api/arch_doc into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/code_autofix" not in mtxt:
    mtxt = mtxt.replace(
        "from code_transfer_mesh import run_self_correcting_breakdown",
        "from code_transfer_mesh import run_self_correcting_breakdown, heal_all_modules\nfrom arch_blueprint_gen import generate_architecture_md",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/code_mesh":',
        'if self.path == "/api/arch_doc": return self.send_raw(json.dumps(generate_architecture_md()).encode(), "application/json")\n        if self.path == "/api/code_mesh":',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/node_heal":',
        'if self.path == "/api/code_autofix": return self.send_raw(json.dumps(heal_all_modules()).encode(), "application/json")\n        if self.path == "/api/node_heal":',
    )
    m3d.write_text(mtxt)

# 3. Add AUTOFIX button to hud_3d.html & handler in hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="fix-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="code-go" style="border-color:#00ff88;color:#00ff88">CODE_3D</button>',
        '<button id="code-go" style="border-color:#00ff88;color:#00ff88">CODE_3D</button> <button id="fix-go" style="border-color:#ffd740;color:#ffd740">AUTOFIX</button>',
    )
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "fix-go" not in jtxt:
    fix_js = """
document.getElementById('fix-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'SELF_HEALING...';
  const j = await api('/api/code_autofix', {});
  document.getElementById('tp').textContent = `AUTOFIX (${j.zero_error_status})`;
  document.getElementById('txt').value = JSON.stringify({
    zero_error_status: j.zero_error_status,
    auto_repaired: j.auto_repaired_this_cycle,
    total_loc: j.total_lines_of_code,
    total_functions: j.total_verified_functions,
    transfers: j.live_code_transfers,
  }, null, 2);
  st.textContent = 'HEALED_0_ERR';
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", fix_js + "\nfunction draw()")
    js_p.write_text(jtxt)

# 4. Expose build_architecture_blueprint in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "build_architecture_blueprint" not in gtxt:
    tool = '''
@mcp.tool()
def build_architecture_blueprint() -> dict:
    """Auto-generate ARCHITECTURE.md documenting all live ports, 3D WebGL layers, MCP tools, and verified modules."""
    from arch_blueprint_gen import generate_architecture_md
    return generate_architecture_md()
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

print("AUTOFIX_AND_ARCHITECTURE_BLUEPRINT_PATCHED")
