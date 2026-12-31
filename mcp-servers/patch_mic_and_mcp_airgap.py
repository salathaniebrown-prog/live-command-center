from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/mic_capture_rx.wav" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/mic_capture_rx.wav\n")

# 1. Add POST /api/fsk_mic_listen to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/fsk_mic_listen" not in mtxt:
    mtxt = mtxt.replace(
        "from acoustic_demod import demodulate_fsk_wav",
        "from acoustic_demod import demodulate_fsk_wav\nfrom acoustic_mic_rx import listen_and_demodulate",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/fsk_modem":',
        'if self.path == "/api/fsk_mic_listen": return self.send_raw(json.dumps(listen_and_demodulate(int(req.get("seconds", 4)))).encode(), "application/json")\n        if self.path == "/api/fsk_modem":',
    )
    m3d.write_text(mtxt)

# 2. Expose 3 MCP Air-Gap & Quorum tools in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "mint_quorum_proof" not in gtxt:
    tools = '''
@mcp.tool()
def mint_quorum_proof(proposal: str = "MCP_STATE_COMMIT") -> dict:
    """Compute and sign a 4-voter Byzantine Fault-Tolerant quorum attestation across Termux, MCP, Alstra, and UAV nodes."""
    from mesh_quorum import compute_byzantine_quorum
    return compute_byzantine_quorum(proposal)

@mcp.tool()
def transmit_fsk_beacon(play_speaker: bool = False) -> dict:
    """Modulate the active Ed25519 quorum proof into a 1250Hz/1850Hz BFSK WAV beacon."""
    from acoustic_modem import encode_proof_to_fsk_wav
    return encode_proof_to_fsk_wav(play_audio=play_speaker)

@mcp.tool()
def decode_fsk_beacon(listen_mic_seconds: int = 0) -> dict:
    """Demodulate an acoustic FSK proof via Goertzel frequency bins from WAV or live Termux microphone."""
    if listen_mic_seconds > 0:
        from acoustic_mic_rx import listen_and_demodulate
        return listen_and_demodulate(listen_mic_seconds)
    from acoustic_demod import demodulate_fsk_wav
    return demodulate_fsk_wav()
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tools + '\nif __name__ == "__main__":'))

print("MIC_RX_AND_MCP_AIRGAP_PATCHED")
