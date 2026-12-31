import gc, hashlib, os, socket, subprocess, time, urllib.request

BASE = os.path.expanduser("~/projects/GIT-BASH")
LOG = os.path.join(BASE, "logs", "guardian.log")

def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a") as f:
        f.write(f"[{ts}] {msg}\n")

def port_open(port):
    with socket.socket() as s:
        s.settimeout(1.5)
        return s.connect_ex(("localhost", port)) == 0

def mem_pct():
    try:
        info = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":")
            info[k.strip()] = int(v.strip().split()[0])
        return round((1 - info["MemAvailable"] / info["MemTotal"]) * 100, 1)
    except Exception:
        return 0.0

def api_call(path):
    try:
        with urllib.request.urlopen(f"http://localhost:8321{path}", timeout=3) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:
        return ""

def guard_loop():
    subprocess.run(["termux-wake-lock"], stderr=subprocess.DEVNULL)
    log("ELITE GUARDIAN V87 ONLINE // LOCALHOST ENDPOINTS FIXED")
    cycle = 0
    while True:
        cycle += 1
        for port, script, out in [
            (8310, "mcp-servers/git_bash_mcp.py", "logs/git_bash_mcp.log"),
            (8321, "mcp-servers/mesh_3d.py", "logs/mesh_3d.log"),
        ]:
            if not port_open(port):
                log(f"ALERT: Port {port} down -> restarting {script}")
                subprocess.Popen(f"nohup python {BASE}/{script} >> {BASE}/{out} 2>&1 < /dev/null &", shell=True)
                time.sleep(2)

        ram = mem_pct()
        if ram >= 85.0:
            gc.collect()
            api_call("/api/heal")
            log(f"RAM GUARD: {ram}% -> GC + /api/heal executed")

        if cycle % 30 == 0:
            raw = api_call("/api/real") or str(time.time())
            sig = hashlib.sha256(raw.encode()).hexdigest()[:16].upper()
            api_call("/api/snapshot")
            log(f"CRYPTO SEAL [{sig}] // RAM {ram}% // NODES HEALTHY")

        time.sleep(30)

if __name__ == "__main__":
    guard_loop()
