from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="bm-bar"' not in htxt:
    bm_html = '<div id="bm-bar" style="position:fixed;top:92px;left:8px;display:flex;gap:4px;z-index:3"><button class="bm" data-y="-0.18" data-p="0.52" data-z="4.8">CAM:EARTH</button><button class="bm" data-y="0.4" data-p="0.15" data-z="7.5">CAM:SOLAR</button><button class="bm" data-y="-0.18" data-p="0.54" data-z="4.55">CAM:SWARM</button><button class="bm" data-y="0.4" data-p="0.35" data-z="13.5">CAM:CAGE</button></div>'
    htxt = htxt.replace('<div id="lbls"></div>', bm_html + '\n<div id="lbls"></div>')
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "document.querySelectorAll('.bm')" not in jtxt:
    bm_js = """
document.querySelectorAll('.bm').forEach(btn => {
  btn.onclick = () => {
    flockMode = 'FREE';
    flkBtn.textContent = 'SAT_VIEW:FREE';
    yaw = parseFloat(btn.dataset.y);
    pitch = parseFloat(btn.dataset.p);
    zoom = parseFloat(btn.dataset.z);
    locked = true;
    updLk();
    syncCam();
  };
});
"""
    jtxt = jtxt.replace("function draw()", bm_js + "\nfunction draw()")
    js_p.write_text(jtxt)

print("CAMERA_BOOKMARKS_PATCHED")
