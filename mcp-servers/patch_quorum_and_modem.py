from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
for item in (
    "mcp-servers/byzantine_quorum_proof.json",
    "mcp-servers/acoustic_modem_telemetry.json",
    "mcp-servers/proof_fsk_beacon.wav",
):
    if item not in gi.read_text():
        with gi.open("a") as f:
            f.write(item + "\n")

# 1. Wire /api/quorum and /api/fsk_modem into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/quorum" not in mtxt:
    mtxt = mtxt.replace(
        "from mavlink_sim_pulse import emit_mavlink_v2_heartbeat_and_pos",
        "from mavlink_sim_pulse import emit_mavlink_v2_heartbeat_and_pos\nfrom mesh_quorum import compute_byzantine_quorum\nfrom acoustic_modem import encode_proof_to_fsk_wav, WAV_OUT",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/doctor":',
        'if self.path == "/api/quorum": return self.send_raw(json.dumps(compute_byzantine_quorum()).encode(), "application/json")\n        if self.path == "/api/fsk_beacon.wav":\n            if not WAV_OUT.exists(): encode_proof_to_fsk_wav(False)\n            return self.send_raw(WAV_OUT.read_bytes(), "audio/wav")\n        if self.path == "/api/doctor":',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/mav_pulse":',
        'if self.path == "/api/fsk_modem": return self.send_raw(json.dumps(encode_proof_to_fsk_wav(bool(req.get("play", False)))).encode(), "application/json")\n        if self.path == "/api/mav_pulse":',
    )
    m3d.write_text(mtxt)

# 2. Add QUORUM and FSK_TX buttons to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="qrm-go"' not in htxt:
    htxt = htxt.replace(
        '<button id="mav-tx" style="border-color:#00ffd5;color:#00ffd5">MAV_TX</button>',
        '<button id="mav-tx" style="border-color:#00ffd5;color:#00ffd5">MAV_TX</button> <button id="qrm-go" style="border-color:#ffd740;color:#ffd740">BFT_QUORUM</button> <button id="fsk-tx" style="border-color:#ff80df;color:#ff80df">FSK_WAV</button>',
    )
    html_p.write_text(htxt)

# 3. Wire BFT_QUORUM and FSK_WAV buttons in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "qrm-go" not in jtxt:
    js_btns = """
document.getElementById('qrm-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'QUORUM...';
  const r = await fetch('/api/quorum');
  const j = await r.json();
  document.getElementById('tp').textContent = 'BYZANTINE_QUORUM_PROOF';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.quorum_reached ? `BFT_${j.yes_votes}/${j.total_voters}` : 'NO_QUORUM';
  poll();
};
document.getElementById('fsk-tx').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'MODULATING...';
  const j = await api('/api/fsk_modem', { play: false });
  document.getElementById('tp').textContent = 'ACOUSTIC_FSK_MODEM';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `WAV_${j.duration_sec}s`;
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", js_btns + "\nfunction draw()")
    js_p.write_text(jtxt)

print("QUORUM_AND_ACOUSTIC_MODEM_PATCHED")
