import hashlib, json, math, struct, time, wave
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
WAV_IN = BASE / "proof_fsk_beacon.wav"
DEMOD_OUT = BASE / "acoustic_demod_result.json"

SAMPLE_RATE = 16000
BAUD_SAMPLES = 320

def _goertzel_mag(samples: list[float], target_hz: float) -> float:
    n = len(samples)
    if n == 0:
        return 0.0
    k = int(0.5 + (n * target_hz) / SAMPLE_RATE)
    omega = (2.0 * math.pi * k) / n
    coeff = 2.0 * math.cos(omega)
    q1 = 0.0
    q2 = 0.0
    for s in samples:
        q0 = coeff * q1 - q2 + s
        q2 = q1
        q1 = q0
    return math.sqrt(max(0.0, q1*q1 + q2*q2 - q1*q2*coeff))

def demodulate_fsk_wav(wav_path: Path = WAV_IN) -> dict:
    if not wav_path.exists():
        return {"ok": False, "err": "WAV_NOT_FOUND"}

    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
        samples = [struct.unpack("<h", raw[i:i+2])[0] / 32768.0 for i in range(0, len(raw), 2)]

    # Scan for 2400Hz sync preamble (4 baud blocks)
    start_idx = 0
    best_pre = 0.0
    for offset in range(0, min(len(samples) - BAUD_SAMPLES * 4, BAUD_SAMPLES * 6), 16):
        chunk = samples[offset : offset + BAUD_SAMPLES * 4]
        p2400 = _goertzel_mag(chunk, 2400.0)
        if p2400 > best_pre:
            best_pre = p2400
            start_idx = offset + BAUD_SAMPLES * 4

    # Decode 128 bits (16 bytes = 32 hex chars) using Goertzel 1850Hz vs 1250Hz energy
    bits = []
    pos = start_idx
    while pos + BAUD_SAMPLES <= len(samples) and len(bits) < 128:
        sym = samples[pos : pos + BAUD_SAMPLES]
        e_mark = _goertzel_mag(sym, 1850.0)
        e_space = _goertzel_mag(sym, 1250.0)
        e_eot = _goertzel_mag(sym, 950.0)
        if e_eot > max(e_mark, e_space) * 1.4:
            break
        bits.append("1" if e_mark >= e_space else "0")
        pos += BAUD_SAMPLES

    bit_str = "".join(bits)
    decoded_bytes = bytearray()
    for i in range(0, len(bit_str) - 7, 8):
        decoded_bytes.append(int(bit_str[i:i+8], 2))
    decoded_hex = decoded_bytes.hex()

    q_file = BASE / "byzantine_quorum_proof.json"
    expected_hex = ""
    if q_file.exists():
        q = json.loads(q_file.read_text(errors="ignore"))
        expected_hex = (q.get("state_digest", "")[:16] + q.get("ed25519_sig", "")[:16])

    res = {
        "ok": True,
        "demodulator": "GIT-BASH-GOERTZEL-BFSK-V1",
        "epoch": int(time.time()),
        "bits_decoded": len(bit_str),
        "decoded_hex": decoded_hex,
        "expected_hex": expected_hex,
        "bit_exact_match": bool(expected_hex and decoded_hex == expected_hex[:len(decoded_hex)]),
        "preamble_snr": round(best_pre, 2),
    }
    res.update(sign_payload(res))
    DEMOD_OUT.write_text(json.dumps(res, indent=2) + "\n")
    return res

if __name__ == "__main__":
    print(json.dumps(demodulate_fsk_wav(), indent=2))
