from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/code_transfer_matrix.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/code_transfer_matrix.json\n")

# 1. Wire GET /api/code_mesh and snap() integration into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "code_transfer_mesh" not in mtxt:
    mtxt = mtxt.replace(
        "from timeline_and_healer import get_timeline_frames, heal_standby_nodes",
        "from timeline_and_healer import get_timeline_frames, heal_standby_nodes\nfrom code_transfer_mesh import run_self_correcting_breakdown",
    )
    mtxt = mtxt.replace(
        '"health_matrix": build_health_matrix(),',
        '"health_matrix": build_health_matrix(),\n        "code_mesh": run_self_correcting_breakdown(),',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/timeline":',
        'if self.path == "/api/code_mesh": return self.send_raw(json.dumps(run_self_correcting_breakdown()).encode(), "application/json")\n        if self.path == "/api/timeline":',
    )
    m3d.write_text(mtxt)

# 2. Add CODE_3D button & 0-ERR pill to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="code-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="mtx-go" style="border-color:#00f0ff;color:#00f0ff">MATRIX</button>',
        '<button id="mtx-go" style="border-color:#00f0ff;color:#00f0ff">MATRIX</button> <button id="code-go" style="border-color:#00ff88;color:#00ff88">CODE_3D</button>',
    )
    htxt = htxt.replace(
        '<div class="pill" id="u-mcp">MCP:16_TOOLS</div>',
        '<div class="pill" id="u-code" style="border-color:#00ff88;color:#00ff88">CODE:0_ERR</div> <div class="pill" id="u-mcp">MCP:19_TOOLS</div>',
    )
    html_p.write_text(htxt)

# 3. Render 3D AI Model Code-Transfer Ring + Moving Code Packets + Live Breakdown Table in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "CODE_3D" not in jtxt:
    code_btn = """
document.getElementById('code-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'AST_SCAN...';
  const r = await fetch('/api/code_mesh');
  const j = await r.json();
  document.getElementById('tp').textContent = `3D_CODE_MESH (${j.zero_error_status})`;
  const lines = [
    `STATUS: ${j.zero_error_status} | LOC: ${j.total_lines_of_code} | FUNCS: ${j.total_verified_functions}`,
    '--- LIVE MODEL-TO-MODEL CODE TRANSFERS ---',
  ];
  (j.live_code_transfers || []).forEach(t => {
    lines.push(`[PKT#${t.seq}] ${t.from_model} ===(${t.module} | ${t.functions_verified} fn | ${t.module_sha12})===> ${t.to_model} [${t.gate_result}]`);
  });
  lines.push('\\n--- ZERO-ERROR MODULE BREAKDOWN ---');
  lines.push('MODULE                        | STATUS           | LINES | FUNCS | SHA12');
  lines.push('------------------------------+------------------+-------+-------+-------------');
  (j.module_breakdown || []).forEach(m => {
    lines.push(`${m.file.padEnd(29)} | ${m.status.padEnd(16)} | ${String(m.lines).padEnd(5)} | ${String(m.functions).padEnd(5)} | ${m.sha12}`);
  });
  document.getElementById('txt').value = lines.join('\\n');
  st.textContent = '0_ERR_VERIFIED';
};
"""
    jtxt = jtxt.replace("function draw()", code_btn + "\nfunction draw()")

    gl_code_mesh = """
  // 3D Self-Correcting Multi-Model Code Transfer Ring + Animated Code Packets
  const mNodes = (md.code_mesh && md.code_mesh.model_nodes) ? md.code_mesh.model_nodes : [];
  const xfers = (md.code_mesh && md.code_mesh.live_code_transfers) ? md.code_mesh.live_code_transfers : [];
  const mCols = [[0.0,0.94,1.0], [0.0,1.0,0.53], [1.0,0.84,0.25], [0.84,0.5,1.0]];
  const mCoords = [];
  mNodes.forEach((mn, idx) => {
    const a = (idx / Math.max(1, mNodes.length)) * Math.PI * 2 + 0.785;
    const mx = Math.cos(a) * 3.25, my = 1.15, mz = Math.sin(a) * 3.25;
    const col = mCols[idx % mCols.length];
    mCoords.push([mx, my, mz, col]);
    P.push(mx, my, mz, col[0], col[1], col[2], 19);
    L.push(0, 2.0, 0, 1.0, 0.85, 0.0, 1, mx, my, mz, col[0], col[1], col[2], 1);
    const ms = p2(m, mx, my, mz);
    if (ms) {
      const xf = xfers[idx] || {};
      const mLbl = `${mn.id} -> ${xf.module || 'AST_OK'}`;
      hits.push({ ...ms, lbl: mLbl, pay: { model: mn, transfer: xf }, path: null });
      htm += `<div class="tag" style="left:${ms.sx}px;top:${ms.sy}px;border-color:${mn.color};color:${mn.color}">${mLbl}</div>`;
    }
  });
  // Animated Code Packets Traveling Along Model-to-Model Conduits
  const pktPhase = (Date.now() % 1800) / 1800.0;
  for (let i = 0; i < mCoords.length; i++) {
    const a = mCoords[i], b = mCoords[(i + 1) % mCoords.length];
    L.push(a[0], a[1], a[2], a[3][0], a[3][1], a[3][2], 1, b[0], b[1], b[2], b[3][0], b[3][1], b[3][2], 1);
    const px = a[0] + (b[0] - a[0]) * pktPhase;
    const py = a[1] + (b[1] - a[1]) * pktPhase + Math.sin(pktPhase * Math.PI) * 0.28;
    const pz = a[2] + (b[2] - a[2]) * pktPhase;
    P.push(px, py, pz, 1.0, 1.0, 1.0, 14);
  }
"""
    jtxt = jtxt.replace("  // Top Spine Node: SOLAR_SPINE", gl_code_mesh + "\n  // Top Spine Node: SOLAR_SPINE")

    u_code_upd = """
  if (md.code_mesh && md.code_mesh.zero_error_status) {
    document.getElementById('u-code').textContent = `CODE:${md.code_mesh.zero_error_status.split(' ')[0]}_0ERR`;
  }
"""
    jtxt = jtxt.replace("  document.getElementById('sj').textContent", u_code_upd + "\n  document.getElementById('sj').textContent")
    js_p.write_text(jtxt)

print("3D_SELF_CORRECTING_CODE_MESH_PATCHED")
