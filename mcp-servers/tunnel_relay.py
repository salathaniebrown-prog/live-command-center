import json, os, re, shutil, signal, subprocess, time
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
LOGS = Path.home() / "projects/GIT-BASH/logs"
TUNNEL_STATE = BASE / "cloudflared_tunnel_state.json"
TUNNEL_PID = LOGS / "cloudflared.pid"
TUNNEL_LOG = LOGS / "cloudflared.log"

def manage_readonly_tunnel(action: str = "status") -> dict:
    act = action.lower().strip()
    if act == "stop":
        if TUNNEL_PID.exists():
            try:
                os.kill(int(TUNNEL_PID.read_text().strip()), signal.SIGTERM)
            except Exception:
                pass
            TUNNEL_PID.unlink(missing_ok=True)
        state = {"active": False, "url": None, "target": "http://127.0.0.1:8321 (READ-ONLY)", "epoch": int(time.time())}
        state.update(sign_payload(state))
        TUNNEL_STATE.write_text(json.dumps(state, indent=2) + "\n")
        return state

    if act == "start":
        if not shutil.which("cloudflared"):
            return {"ok": False, "active": False, "err": "INSTALL_WITH: pkg install cloudflared"}
        if not TUNNEL_PID.exists():
            TUNNEL_LOG.unlink(missing_ok=True)
            proc = subprocess.Popen(
                ["cloudflared", "tunnel", "--url", "http://127.0.0.1:8321", "--no-autoupdate"],
                stdout=open(TUNNEL_LOG, "w"),
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            TUNNEL_PID.write_text(str(proc.pid))
            for _ in range(16):
                if TUNNEL_LOG.exists():
                    txt = TUNNEL_LOG.read_text(errors="ignore")
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", txt)
                    if m:
                        break
                time.sleep(0.5)

    url = None
    active = False
    if TUNNEL_PID.exists():
        try:
            os.kill(int(TUNNEL_PID.read_text().strip()), 0)
            active = True
        except Exception:
            TUNNEL_PID.unlink(missing_ok=True)
    if TUNNEL_LOG.exists():
        m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", TUNNEL_LOG.read_text(errors="ignore"))
        if m:
            url = m.group(0)

    state = {
        "ok": True,
        "active": active,
        "url": url,
        "target": "http://127.0.0.1:8321 (READ-ONLY MIRROR)",
        "epoch": int(time.time()),
    }
    state.update(sign_payload(state))
    TUNNEL_STATE.write_text(json.dumps(state, indent=2) + "\n")
    return state

if __name__ == "__main__":
    print(json.dumps(manage_readonly_tunnel("status"), indent=2))
