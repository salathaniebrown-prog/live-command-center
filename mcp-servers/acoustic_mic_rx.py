import json, subprocess, time
from pathlib import Path
from acoustic_demod import demodulate_fsk_wav

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
MIC_WAV = BASE / "mic_capture_rx.wav"

def listen_and_demodulate(seconds: int = 4) -> dict:
    dur = max(2, min(10, int(seconds)))
    MIC_WAV.unlink(missing_ok=True)
    rec = subprocess.run(
        ["termux-microphone-record", "-f", str(MIC_WAV), "-l", str(dur), "-r", "16000", "-c", "1"],
        capture_output=True, text=True
    )
    if rec.returncode != 0:
        return {"ok": False, "err": "TERMUX_API_MIC_UNAVAILABLE", "detail": rec.stderr.strip()[:100]}
    time.sleep(dur + 0.5)
    subprocess.run(["termux-microphone-record", "-q"], capture_output=True)
    if not MIC_WAV.exists():
        return {"ok": False, "err": "NO_AUDIO_CAPTURED"}
    res = demodulate_fsk_wav(MIC_WAV)
    res["source"] = "termux-microphone-16khz"
    return res

if __name__ == "__main__":
    print(json.dumps(listen_and_demodulate(3), indent=2))
