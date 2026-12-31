from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add /api/alstra_council POST route to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/alstra_council" not in mtxt:
    mtxt = mtxt.replace(
        "from mcp_manifest_gen import generate_client_config",
        "from mcp_manifest_gen import generate_client_config\nfrom llm_router import run_tri_model_council",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/email_sync":',
        'if self.path == "/api/alstra_council":\n            return self.send_raw(json.dumps(run_tri_model_council(req.get("prompt", "Audit Alstra mesh"), bool(req.get("email", False)))).encode(), "application/json")\n        if self.path == "/api/email_sync":',
    )
    m3d.write_text(mtxt)

# 2. Add Alstra AI Council input + button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="ai-q"' not in htxt:
    htxt = htxt.replace(
        '<button id="em">SYNC</button>',
        '<button id="em">SYNC</button> <input id="ai-q" style="width:120px" placeholder="Alstra prompt..."> <button id="ai-go" style="border-color:#d580ff;color:#d580ff">ALSTRA_AI</button>',
    )
    html_p.write_text(htxt)

# 3. Wire button click + 3D ALSTRA_COUNCIL spine node in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "ai-go" not in jtxt:
    handler = """
document.getElementById('ai-go').onclick = async () => {
  const st = document.getElementById('st'), q = document.getElementById('ai-q').value.trim() || 'Synthesize Alstra + Solar + Satellite mesh status';
  st.textContent = 'COUNCIL...';
  const j = await api('/api/alstra_council', { prompt: q, email: false });
  document.getElementById('tp').textContent = 'ALSTRA_QUAD_COUNCIL';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.ok ? 'AI_SIGNED' : 'AI_ERR';
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", handler + "\nfunction draw()")
    js_p.write_text(jtxt)

print("ALSTRA_BOTH_PATCHED_OK")
