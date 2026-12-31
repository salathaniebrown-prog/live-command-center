import os, time, json, shutil, subprocess, urllib.request
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp"))
STATE_FILE = TMP / "astra_tunnel_365.json"
LOG_FILE = TMP / "astra_cloudflared.log"
TS_LOG = TMP / "astra_tailscale.log"
TS_SOCK = TMP / "tailscaled.sock"
TS_STATE = Path.home() / ".tailscale_astra.state"
CONFIG_FILE = Path.home() / ".cloudflared" / "config.yml"
CANDIDATES = Array.of("http://localhost:8321", "http://localhost:8325") if False else ["http://localhost:8321", "http://localhost:8325"]

def write_state(status, mode, target, restarts, ts_info, last_err=""):
    STATE_FILE.write_text(json.dumps({
        "status": status, "mode": mode, "target": target,
        "restarts": restarts, "tailscale_p2p": ts_info,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "last_error": last_err
    }, indent=2))

def find_live_local():
    for u in CANDIDATES:
        try:
            with urllib.request.urlopen(u, timeout=3) as r:
                if r.status == 200:
                    return u
        except Exception:
            pass
    return ""

def ensure_tailscale_peer():
    if not shutil.which("tailscale") or not shutil.which("tailscaled"):
        return {"state": "NOT_INSTALLED", "ip": "", "dns": ""}
    if subprocess.call(["pgrep", "-f", "tailscaled"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        subprocess.Popen(
            ["tailscaled", "--tun=userspace-networking", f"--socket={TS_SOCK}", f"--state={TS_STATE}"],
            stdout=TS_LOG.open("a"), stderr=subprocess.STDOUT
        )
        time.sleep(2)
    try:
        out = subprocess.check_output(["tailscale", f"--socket={TS_SOCK}", "status", "--json"], timeout=4, text=True)
        data = json.loads(out)
        backend = data.get("BackendState", "Stopped")
        self_node = data.get("Self", {})
        ips = self_node.get("TailscaleIPs", [])
        dns = self_node.get("DNSName", "").rstrip(".")
        if backend == "Running":
            subprocess.run(["tailscale", f"--socket={TS_SOCK}", "serve", "--bg", "8321"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["tailscale", f"--socket={TS_SOCK}", "serve", "--bg", "--https=8325", "8325"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"state": backend, "ip": ips[0] if ips else "", "dns": dns}
    except Exception as e:
        return {"state": "INIT", "ip": "", "dns": "", "err": str(e)}

def run_daemon():
    restarts = 0
    while True:
        target = find_live_local()
        ts_info = ensure_tailscale_peer()
        if subprocess.call(["pgrep", "-f", "hypermesh_8325"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
            subprocess.Popen(["nohup", "python3", "-u", str(Path.home() / "projects/GIT-BASH/mcp-servers/hypermesh_8325.py")], stdout=open(TMP / "hypermesh_8325.log", "a"), stderr=subprocess.STDOUT)
        if not target:
            write_state("WAITING_LOCAL_HUD", "cf+wireguard", "", restarts, ts_info, "8321/8325 offline")
            time.sleep(5)
            continue

        if not CONFIG_FILE.exists():
            mode = "wireguard_only" if ts_info.get("state") == "Running" else "unconfigured"
            st = "WIREGUARD_P2P_LIVE" if mode == "wireguard_only" else "MISSING_CONFIG"
            write_state(st, mode, target, restarts, ts_info, "cloudflared config.yml missing")
            time.sleep(10)
            continue

        write_state("NAMED_TUNNEL_LIVE_365", "cf+wireguard", target, restarts, ts_info)
        proc = subprocess.Popen(
            ["cloudflared", "tunnel", "--no-autoupdate", "--protocol", "http2", "--ha-connections", "1", "run"],
            stdout=LOG_FILE.open("a"), stderr=subprocess.STDOUT
        )
        proc.wait()
        restarts += 1
        ts_info = ensure_tailscale_peer()
        fb_st = "FALLBACK_WIREGUARD_P2P" if ts_info.get("state") == "Running" else "RECONNECTING"
        write_state(fb_st, "wireguard_fallback", target, restarts, ts_info, "CF worker exited, WireGuard P2P active")
        time.sleep(4)

if __name__ == "__main__":
    run_daemon()
