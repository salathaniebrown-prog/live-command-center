#!/usr/bin/env python3
import glob, os, socket, subprocess, time

ROOT = os.path.expanduser("~/live-command-center")
PORTS = [8088, 8090, 8099, 8152, 8160, 8170]
SCRIPTS = {}

def map_scripts():
    for p in PORTS:
        if p == 8088:
            SCRIPTS[p] = os.path.join(ROOT, "hud_8088_server.py")
            continue
        if p == 8099 and os.path.exists(os.path.join(ROOT, "slstra_genius_brain_8099.py")):
            SCRIPTS[p] = os.path.join(ROOT, "slstra_genius_brain_8099.py")
            continue
        if p == 8170:
            SCRIPTS[p] = os.path.join(ROOT, "cf_ingress_proxy_8170.py")
            continue
        if p == 8160:
            SCRIPTS[p] = os.path.join(ROOT, "nexus_ai_engine_8160.py")
            continue
        if p == 8152:
            m = [f for f in glob.glob(os.path.join(ROOT, "*.py")) if "pc_ui.html" in open(f, errors="ignore").read()]
            if m: SCRIPTS[p] = m[0]; continue
        m = [f for f in glob.glob(os.path.join(ROOT, "*.py")) if str(p) in open(f, errors="ignore").read() and "watchdog" not in f and "nexus_" not in f]
        if m: SCRIPTS[p] = m[0]

def is_open(port):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0

def heal(port):
    scr = SCRIPTS.get(port)
    if not scr or not os.path.exists(scr): return
    logf = open(os.path.join(ROOT, f"node_{port}.log"), "a")
    subprocess.Popen(["python3", scr], stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
    subprocess.Popen(["termux-notification", "--id", f"wd-{port}", "--title", "ASTRA WATCHDOG HEALED", "--content", f"Relaunched :{port} ({os.path.basename(scr)})"])

map_scripts()
print("WATCHDOG MAPPED:", {k: os.path.basename(v) for k, v in SCRIPTS.items()}, flush=True)

while True:
    cf_chk = subprocess.run(["pgrep", "-f", "cf_edge_keepalive.py"], capture_output=True)
    if cf_chk.returncode != 0:
        subprocess.Popen(["python3", os.path.join(ROOT, "cf_edge_keepalive.py")], stdout=open(os.path.join(ROOT, "cf_daemon.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True)
    for port in PORTS:
        if not is_open(port):
            heal(port)
            time.sleep(1)
    time.sleep(5)
# END WATCHDOG
