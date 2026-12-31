from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
for item in ("mcp-servers/voice_briefing_last.json", "mcp-servers/cloudflared_tunnel_state.json"):
    if item not in gi.read_text():
        with gi.open("a") as f:
            f.write(item + "\n")

# 1. Wire POST /api/tts_speak and POST /api/tunnel into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/tts_speak" not in mtxt:
    mtxt = mtxt.replace(
        "from arch_blueprint_gen import generate_architecture_md",
        "from arch_blueprint_gen import generate_architecture_md\nfrom voice_briefing import speak_roc_briefing\nfrom tunnel_relay import manage_readonly_tunnel",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/code_autofix":',
        'if self.path == "/api/tts_speak": return self.send_raw(json.dumps(speak_roc_briefing(req.get("text", ""))).encode(), "application/json")\n        if self.path == "/api/tunnel": return self.send_raw(json.dumps(manage_readonly_tunnel(req.get("action", "status"))).encode(), "application/json")\n        if self.path == "/api/code_autofix":',
    )
    m3d.write_text(mtxt)

# 2. Add SPEAK and TUNNEL buttons to hud_3d.html and handlers to hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="tts-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="fix-go" style="border-color:#ffd740;color:#ffd740">AUTOFIX</button>',
        '<button id="fix-go" style="border-color:#ffd740;color:#ffd740">AUTOFIX</button> <button id="tts-go" style="border-color:#00ffd5;color:#00ffd5">SPEAK</button> <button id="tun-go" style="border-color:#d580ff;color:#d580ff">TUNNEL:OFF</button>',
    )
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "tts-go" not in jtxt:
    btns = """
let tunOn = false;
document.getElementById('tts-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'SPEAKING...';
  const j = await api('/api/tts_speak', {});
  document.getElementById('tp').textContent = 'VOICE_TTS_BRIEFING';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.spoken_via_android_tts ? 'TTS_SPOKEN' : 'TTS_TEXT_OK';
};
document.getElementById('tun-go').onclick = async () => {
  const st = document.getElementById('st'), tb = document.getElementById('tun-go');
  tunOn = !tunOn;
  st.textContent = tunOn ? 'TUNNEL_UP...' : 'TUNNEL_DOWN...';
  const j = await api('/api/tunnel', { action: tunOn ? 'start' : 'stop' });
  tb.textContent = j.active ? 'TUNNEL:ON' : 'TUNNEL:OFF';
  document.getElementById('tp').textContent = 'READONLY_TUNNEL_8321';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.url ? 'TUNNEL_LIVE' : (j.err || 'TUNNEL_OFF');
};
"""
    jtxt = jtxt.replace("function draw()", btns + "\nfunction draw()")
    js_p.write_text(jtxt)

# 3. Expose speak_briefing and toggle_readonly_tunnel as MCP tools in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "speak_briefing" not in gtxt:
    tools = '''
@mcp.tool()
def speak_briefing(custom_text: str = "") -> dict:
    """Read the live 5-node cluster, CISA KEV, and orbital telemetry briefing aloud via Android TTS."""
    from voice_briefing import speak_roc_briefing
    return speak_roc_briefing(custom_text)

@mcp.tool()
def toggle_readonly_tunnel(action: str = "status") -> dict:
    """Start, stop, or inspect the read-only Cloudflare tunnel exposing port 8321 safely."""
    from tunnel_relay import manage_readonly_tunnel
    return manage_readonly_tunnel(action)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tools + '\nif __name__ == "__main__":'))

print("VOICE_TTS_AND_READONLY_TUNNEL_PATCHED")
