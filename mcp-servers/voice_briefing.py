import json, shutil, subprocess, time
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
TTS_STATE = BASE / "voice_briefing_last.json"

def speak_roc_briefing(custom_text: str = "") -> dict:
    if custom_text.strip():
        speech = custom_text.strip()
    else:
        snap_p = BASE / "mesh_snapshot.json"
        d = json.loads(snap_p.read_text(errors="ignore")) if snap_p.exists() else {}
        roc = d.get("roc_posture", {})
        kev_cnt = roc.get("cisa_kev", {}).get("total_kev_cves", 0)
        pct = roc.get("inherited_controls", {}).get("compliance_pct", 100.0)
        mtx = d.get("health_matrix", {}).get("active_nodes", "5/5")
        sats = d.get("sat", {}).get("total_tracked_satellites", 0)
        speech = (
            f"Alstra and Astra Risk Operations Center online. "
            f"Five node cluster active at {mtx}. "
            f"Five hundred forty six inherited controls enforced at {pct} percent compliance. "
            f"Tracking {kev_cnt} CISA known exploited vulnerabilities and {sats} active orbital satellites above Greensboro."
        )

    spoken = False
    if shutil.which("termux-tts-speak"):
        res = subprocess.run(["termux-tts-speak", "-r", "1.05", speech], capture_output=True)
        spoken = res.returncode == 0

    rec = {
        "schema": "GIT-BASH-VOICE-TTS-V1",
        "epoch": int(time.time()),
        "spoken_via_android_tts": spoken,
        "transcript": speech,
    }
    rec.update(sign_payload(rec))
    TTS_STATE.write_text(json.dumps(rec, indent=2) + "\n")
    return rec

if __name__ == "__main__":
    print(json.dumps(speak_roc_briefing(), indent=2))
