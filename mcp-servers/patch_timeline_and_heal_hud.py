from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add /api/timeline (GET) and /api/node_heal (POST) to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/timeline" not in mtxt:
    mtxt = mtxt.replace(
        "from node_health_matrix import build_health_matrix",
        "from node_health_matrix import build_health_matrix\nfrom timeline_and_healer import get_timeline_frames, heal_standby_nodes",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/matrix":',
        'if self.path == "/api/timeline": return self.send_raw(json.dumps(get_timeline_frames(30)).encode(), "application/json")\n        if self.path == "/api/matrix":',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/contain":',
        'if self.path == "/api/node_heal": return self.send_raw(json.dumps(heal_standby_nodes(req.get("node", "ALL")).encode(), "application/json")\n        if self.path == "/api/contain":',
    )
    m3d.write_text(mtxt)

# 2. Expose heal_five_node_cluster in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "heal_five_node_cluster" not in gtxt:
    tool = '''
@mcp.tool()
def heal_five_node_cluster(node: str = "ALL") -> dict:
    """Spin up any standby node across Carbon, Astra, Alstra, Neon, and Hydrogen so the 5-node mesh is 5/5 online."""
    from timeline_and_healer import heal_standby_nodes
    return heal_standby_nodes(node)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Add Interactive Mission Timeline Scrubber slider + HEAL_5 button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="tl-bar"' not in htxt:
    tl_html = '<div id="tl-bar" style="position:fixed;bottom:218px;left:8px;right:8px;background:#040d1ae6;border:1px solid #00f0ff55;border-radius:4px;padding:4px 8px;display:flex;align-items:center;gap:8px;z-index:3;font-size:10px"><button id="tl-live" style="border-color:#00ff88;color:#00ff88">LIVE</button><input id="tl-rng" type="range" min="0" max="29" value="29" style="flex:1"><span id="tl-lbl">SEQ:LIVE</span><button id="heal-go" style="border-color:#ffd740;color:#ffd740">HEAL_5</button></div>'
    htxt = htxt.replace('<div id="ed">', tl_html + '\n<div id="ed">')
    html_p.write_text(htxt)

# 4. Wire Timeline Scrubber slider + HEAL_5 button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "tl-rng" not in jtxt:
    tl_js = """
let tlReplay = false, tlFrames = [];
const tlRng = document.getElementById('tl-rng'), tlLbl = document.getElementById('tl-lbl');
document.getElementById('tl-live').onclick = () => {
  tlReplay = false;
  tlLbl.textContent = 'SEQ:LIVE';
  poll();
};
tlRng.oninput = async () => {
  if (!tlFrames.length) {
    const r = await fetch('/api/timeline');
    const j = await r.json();
    tlFrames = j.frames || [];
    tlRng.max = Math.max(0, tlFrames.length - 1);
  }
  const idx = Math.min(tlFrames.length - 1, parseInt(tlRng.value, 10));
  const fr = tlFrames[idx];
  if (fr) {
    tlReplay = true;
    tlLbl.textContent = `REPLAY#${fr.seq}`;
    document.getElementById('tp').textContent = `TIMELINE_SEQ_${fr.seq}`;
    document.getElementById('txt').value = JSON.stringify(fr, null, 2);
  }
};
document.getElementById('heal-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'HEALING_5...';
  const j = await api('/api/node_heal', { node: 'ALL' });
  document.getElementById('tp').textContent = `5NODE_HEAL (${j.active_nodes})`;
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `ONLINE_${j.active_nodes}`;
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", tl_js + "\nfunction draw()")
    jtxt = jtxt.replace("function applyState(d) {", "function applyState(d) {\n  if (tlReplay) return;")
    js_p.write_text(jtxt)

print("TIMELINE_SCRUBBER_AND_HEAL5_PATCHED")
