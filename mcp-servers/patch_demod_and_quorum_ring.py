from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/acoustic_demod_result.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/acoustic_demod_result.json\n")

# 1. Add quorum state to snap() and GET /api/fsk_demod route in mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "acoustic_demod" not in mtxt:
    mtxt = mtxt.replace(
        "from acoustic_modem import encode_proof_to_fsk_wav, WAV_OUT",
        "from acoustic_modem import encode_proof_to_fsk_wav, WAV_OUT\nfrom acoustic_demod import demodulate_fsk_wav",
    )
    mtxt = mtxt.replace(
        '"drone_swarm": step_ai_drone_swarm(),',
        '"drone_swarm": step_ai_drone_swarm(),\n        "quorum": compute_byzantine_quorum(),',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/quorum": return self.send_raw(json.dumps(compute_byzantine_quorum()).encode(), "application/json")',
        'if self.path == "/api/quorum": return self.send_raw(json.dumps(compute_byzantine_quorum()).encode(), "application/json")\n        if self.path == "/api/fsk_demod": return self.send_raw(json.dumps(demodulate_fsk_wav()).encode(), "application/json")',
    )
    m3d.write_text(mtxt)

# 2. Add FSK_RX demodulate button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="fsk-rx"' not in htxt:
    htxt = htxt.replace(
        '<button id="fsk-tx" style="border-color:#ff80df;color:#ff80df">FSK_WAV</button>',
        '<button id="fsk-tx" style="border-color:#ff80df;color:#ff80df">FSK_WAV</button> <button id="fsk-rx" style="border-color:#7ef9ff;color:#7ef9ff">FSK_RX</button>',
    )
    html_p.write_text(htxt)

# 3. Render pulsing green/gold BFT Quorum Ring around core + FSK_RX button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "BFT Quorum Ring" not in jtxt:
    rx_btn = """
document.getElementById('fsk-rx').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'DEMOD...';
  const r = await fetch('/api/fsk_demod');
  const j = await r.json();
  document.getElementById('tp').textContent = 'GOERTZEL_FSK_DEMOD';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.bit_exact_match ? 'BIT_EXACT_OK' : 'DEMOD_OK';
};
"""
    jtxt = jtxt.replace("function draw()", rx_btn + "\nfunction draw()")

    quorum_ring_gl = """
  // Live Pulsing BFT Quorum Ring Around Core (Green/Gold when quorum_reached)
  const qOk = md.quorum && md.quorum.quorum_reached;
  const pulse = 0.5 + 0.5 * Math.sin(Date.now() * 0.005);
  const qRad = 1.62 + pulse * 0.14;
  const qr = qOk ? (0.1 + pulse * 0.9) : 1.0;
  const qg = qOk ? 0.92 : 0.16;
  const qb = qOk ? (0.45 * (1.0 - pulse)) : 0.33;
  for (let s = 0; s < 48; s++) {
    const a1 = (s / 48) * Math.PI * 2, a2 = ((s + 1) / 48) * Math.PI * 2;
    L.push(Math.cos(a1)*qRad, 0.0, Math.sin(a1)*qRad, qr, qg, qb, 1, Math.cos(a2)*qRad, 0.0, Math.sin(a2)*qRad, qr, qg, qb, 1);
  }
"""
    jtxt = jtxt.replace("  // Vertical Spine Axis", quorum_ring_gl + "\n  // Vertical Spine Axis")
    js_p.write_text(jtxt)

print("DEMOD_AND_QUORUM_RING_PATCHED")
