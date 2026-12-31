import hashlib, json, math, struct, subprocess, time, wave
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
WAV_OUT = BASE / "proof_fsk_beacon.wav"
MODEM_META = BASE / "acoustic_modem_telemetry.json"

# Dual-Tone FSK Air-Gap Modem (Mark '1' = 1850 Hz, Space '0' = 1250 Hz, Preamble = 2400 Hz)
SAMPLE_RATE = 16000
BAUD_SAMPLES = 320  # 50 baud (20ms per bit)

def _tone_frames(freq_hz: float, n_samples: int, amp: float = 0.72) -> bytes:
    buf = bytearray()
    step = (2.0 * math.pi * freq_hz) / SAMPLE_RATE
    for i in range(n_samples):
        val = int(max(-32767, min(32767, math.sin(i * step) * 32767 * amp)))
        buf.extend(struct.pack("<h", val))
    return bytes(buf)

def encode_proof_to_fsk_wav(play_audio: bool = False) -> dict:
    q_file = BASE / "byzantine_quorum_proof.json"
    if q_file.exists():
        q = json.loads(q_file.read_text(errors="ignore"))
        hex_payload = (q.get("state_digest", "")[:16] + q.get("ed25519_sig", "")[:16]) or "4749544241534831"
    else:
        hex_payload = hashlib.sha256(str(time.time()).encode()).hexdigest()[:32]

    raw_bytes = bytes.fromhex(hex_payload[:32])
    bitstream = "".join(f"{b:08b}" for b in raw_bytes)

    pcm = bytearray()
    pcm.extend(_tone_frames(2400.0, BAUD_SAMPLES * 4))  # Sync preamble
    for bit in bitstream:
        pcm.extend(_tone_frames(1850.0 if bit == "1" else 1250.0, BAUD_SAMPLES))
    pcm.extend(_tone_frames(950.0, BAUD_SAMPLES * 2))   # EOT tone

    with wave.open(str(WAV_OUT), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))

    played = False
    if play_audio:
        res = subprocess.run(["termux-media-player", "play", str(WAV_OUT)], capture_output=True)
        played = res.returncode == 0

    meta = {
        "modem": "GIT-BASH-FSK-AIRGAP-V1",
        "epoch": int(time.time()),
        "modulation": "BFSK (1250Hz / 1850Hz @ 50 baud)",
        "encoded_hex": hex_payload[:32],
        "bits_transmitted": len(bitstream),
        "duration_sec": round(len(pcm) / 2 / SAMPLE_RATE, 2),
        "wav_bytes": WAV_OUT.stat().st_size,
        "wav_sha256": hashlib.sha256(WAV_OUT.read_bytes()).hexdigest()[:16],
        "speaker_played": played,
    }
    meta.update(sign_payload(meta))
    MODEM_META.write_text(json.dumps(meta, indent=2) + "\n")
    return meta

if __name__ == "__main__":
    print(json.dumps(encode_proof_to_fsk_wav(play_audio=False), indent=2))
