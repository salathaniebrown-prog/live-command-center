#!/usr/bin/env python3
import hashlib, json, os, re, shutil, socket, subprocess, time, urllib.request

ROOT = os.path.expanduser("~/live-command-center")
os.chdir(ROOT)
subprocess.run(["termux-wake-lock"], check=False)

# 1. Deterministic boot order: Upstreams -> AI Engine -> Unified Ingress -> Watchdog -> Cloudflare Tunnel
PIPELINE = (
    ("HUD-8088",     8088, "hud_8088_server.py",          "node_8088.log"),
    ("NEXUS-8090",   8090, "alstra_unified_8090_gateway.py", "node_8090.log"),
    ("BRAIN-8099",   8099, "slstra_genius_brain_8099.py", "node_8099.log"),
    ("TWIN-8152",    8152, "mux_4node_bridge.py",         "node_8152.log"),
    ("AI-8160",      8160, "nexus_ai_engine_8160.py",     "nexus_8160.log"),
    ("INGRESS-8170", 8170, "cf_ingress_proxy_8170.py",    "ingress_8170.log"),
)

def port_up(pt):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", pt)) == 0

for name, pt, scr, log in PIPELINE:
    fp = os.path.join(ROOT, scr)
    if os.path.exists(fp) and not port_up(pt):
        subprocess.Popen(["python3", fp], stdout=open(os.path.join(ROOT, log), "a"), stderr=subprocess.STDOUT, start_new_session=True)
        time.sleep(0.5)

# 2. Ensure Watchdog & Cloudflare Keepalive are locked in
for daemon, log in (("watchdog_cluster.py", "watchdog.log"), ("cf_edge_keepalive.py", "cf_daemon.log"), ("mediapipe_edge_ml.py", "mediapipe_8113.log")):
    chk = subprocess.run(["pgrep", "-f", daemon], capture_output=True)
    if chk.returncode != 0 and os.path.exists(os.path.join(ROOT, daemon)):
        subprocess.Popen(["python3", os.path.join(ROOT, daemon)], stdout=open(os.path.join(ROOT, log), "a"), stderr=subprocess.STDOUT, start_new_session=True)

# 3. Extract & save active Cloudflare URL if present in cf_tunnel.log
cf_log = os.path.join(ROOT, "cf_tunnel.log")
cf_url_file = os.path.join(ROOT, "cf_tunnel_url.txt")
for _ in range(8):
    if os.path.exists(cf_log):
        txt = open(cf_log, "rb").read().decode("utf-8", errors="ignore")
        m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", txt)
        if m:
            open(cf_url_file, "w").write(m.group(0))
            break
    time.sleep(0.5)

# 4. Trigger Dual-Repo MIRROR_ENGINE & Live Feed Resync via :8160
for ep in ("/api/mirror-now", "/api/resync"):
    try:
        req = urllib.request.Request("http://" + "127.0.0.1" + ":" + str(8160) + ep, method="POST")
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass

# 5. Print Full System Verification Report
print("=== ASTRA / NEXUS FULL SYSTEM VERIFICATION ===")
for name, pt, _, _ in PIPELINE:
    print(f"  {name:<13} (:{pt}) -> {'ONLINE' if port_up(pt) else 'OFFLINE'}")
cf_live = open(cf_url_file).read().strip() if os.path.exists(cf_url_file) else "STARTING..."
print("  CLOUDFLARE EDGE     ->", cf_live or "STARTING...")
try:
    mir = json.loads(urllib.request.urlopen("http://" + "127.0.0.1" + ":" + str(8160) + "/api/mirror", timeout=2).read().decode())
    print(f"  MIRROR PARITY       -> {mir.get('parity_pct')}% [{mir.get('mirror_hash')}] ({mir.get('mirrored_files')} files)")
except Exception:
    pass
