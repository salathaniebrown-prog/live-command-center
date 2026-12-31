from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/mavlink_flight_blackbox.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/mavlink_flight_blackbox.json\n")

# 1. Add /api/mav_pulse route in mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/mav_pulse" not in mtxt:
    mtxt = mtxt.replace(
        "from alstra_webhook import handle_alstra_webhook",
        "from alstra_webhook import handle_alstra_webhook\nfrom mavlink_sim_pulse import emit_mavlink_v2_heartbeat_and_pos",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/drone_cmd":',
        'if self.path == "/api/mav_pulse": return self.send_raw(json.dumps(emit_mavlink_v2_heartbeat_and_pos()).encode(), "application/json")\n        if self.path == "/api/drone_cmd":',
    )
    m3d.write_text(mtxt)

# 2. Add MAV_TX pulse button in hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="mav-tx"' not in htxt:
    htxt = htxt.replace(
        '<button id="uav-md" style="border-color:#ffab00;color:#ffab00">CAR_UAV:PATROL</button>',
        '<button id="uav-md" style="border-color:#ffab00;color:#ffab00">CAR_UAV:PATROL</button> <button id="mav-tx" style="border-color:#00ffd5;color:#00ffd5">MAV_TX</button>',
    )
    html_p.write_text(htxt)

# 3. Wire CAR_POV chase cam on Flying Car click + MAV_TX button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "CAR_POV" not in jtxt:
    old_flk = "flockMode = flockMode === 'ISS_NADIR' ? 'GREENSBORO_NADIR' : (flockMode === 'GREENSBORO_NADIR' ? 'FREE' : 'ISS_NADIR');"
    new_flk = "flockMode = flockMode === 'ISS_NADIR' ? 'GREENSBORO_NADIR' : (flockMode === 'GREENSBORO_NADIR' ? 'CAR_POV' : (flockMode === 'CAR_POV' ? 'FREE' : 'ISS_NADIR'));"
    jtxt = jtxt.replace(old_flk, new_flk)
    jtxt = jtxt.replace(
        "const res = await api('/api/flock_cam', { mode: flockMode === 'FREE' ? 'FREE' : 'SAT_FLOCK_LOCK', target: flockMode });",
        "const res = await api('/api/flock_cam', { mode: flockMode === 'FREE' ? 'FREE' : (flockMode === 'CAR_POV' ? 'CAR_POV' : 'SAT_FLOCK_LOCK'), target: flockMode });",
    )
    jtxt = jtxt.replace(
        "if (md.flock_cam && md.flock_cam.mode === 'SAT_FLOCK_LOCK' && flockMode !== 'FREE')",
        "if (md.flock_cam && (md.flock_cam.mode === 'SAT_FLOCK_LOCK' || md.flock_cam.mode === 'CAR_POV') && flockMode !== 'FREE')",
    )
    mav_btn_js = """
document.getElementById('mav-tx').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'MAV_TX...';
  const j = await api('/api/mav_pulse', {});
  document.getElementById('tp').textContent = 'MAVLINK_V2_BLACKBOX';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = 'MAV_SIGNED';
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", mav_btn_js + "\nfunction draw()")
    js_p.write_text(jtxt)

print("CAR_POV_AND_MAV_TX_PATCHED")
