from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/alstra_webhook_events.jsonl" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/alstra_webhook_events.jsonl\n")

# 1. Wire /api/alstra_webhook route into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/alstra_webhook" not in mtxt:
    mtxt = mtxt.replace(
        "from llm_router import run_tri_model_council",
        "from llm_router import run_tri_model_council\nfrom alstra_webhook import handle_alstra_webhook",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/alstra_council":',
        'if self.path == "/api/alstra_webhook":\n            return self.send_raw(json.dumps(handle_alstra_webhook(req)).encode(), "application/json")\n        if self.path == "/api/alstra_council":',
    )
    m3d.write_text(mtxt)

# 2. Add Auto-Email toggle button next to ALSTRA_AI in hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="ai-mail"' not in htxt:
    htxt = htxt.replace(
        '<button id="ai-go" style="border-color:#d580ff;color:#d580ff">ALSTRA_AI</button>',
        '<button id="ai-go" style="border-color:#d580ff;color:#d580ff">ALSTRA_AI</button> <button id="ai-mail" style="border-color:#80deea;color:#80deea">MAIL:OFF</button>',
    )
    html_p.write_text(htxt)

# 3. Wire MAIL:OFF/ON toggle into hud.js ALSTRA_AI click handler
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "aiMailOn" not in jtxt:
    old_block = """document.getElementById('ai-go').onclick = async () => {
  const st = document.getElementById('st'), q = document.getElementById('ai-q').value.trim() || 'Synthesize Alstra + Solar + Satellite mesh status';
  st.textContent = 'COUNCIL...';
  const j = await api('/api/alstra_council', { prompt: q, email: false });
  document.getElementById('tp').textContent = 'ALSTRA_QUAD_COUNCIL';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.ok ? 'AI_SIGNED' : 'AI_ERR';
  poll();
};"""
    new_block = """let aiMailOn = false;
const aiMailBtn = document.getElementById('ai-mail');
aiMailBtn.onclick = () => {
  aiMailOn = !aiMailOn;
  aiMailBtn.textContent = aiMailOn ? 'MAIL:ON' : 'MAIL:OFF';
  aiMailBtn.style.borderColor = aiMailOn ? '#00ff88' : '#80deea';
  aiMailBtn.style.color = aiMailOn ? '#00ff88' : '#80deea';
};
document.getElementById('ai-go').onclick = async () => {
  const st = document.getElementById('st'), q = document.getElementById('ai-q').value.trim() || 'Synthesize Alstra + Solar + Satellite mesh status';
  st.textContent = aiMailOn ? 'COUNCIL+MAIL...' : 'COUNCIL...';
  const j = await api('/api/alstra_webhook', { source: 'hud-8320', task: q, email: aiMailOn });
  document.getElementById('tp').textContent = 'ALSTRA_WEBHOOK_OUTBOX';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.ok ? (aiMailOn ? 'MAILED_OK' : 'AI_SIGNED') : 'AI_ERR';
  poll();
};"""
    if old_block in jtxt:
        jtxt = jtxt.replace(old_block, new_block)
        js_p.write_text(jtxt)

print("ALSTRA_WEBHOOK_AND_MAIL_TOGGLE_PATCHED")
