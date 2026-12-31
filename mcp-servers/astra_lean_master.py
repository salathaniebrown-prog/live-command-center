import os, gc, time, json, socket, sqlite3, subprocess, pathlib

DIR = pathlib.Path.home() / "projects/GIT-BASH"
DB = DIR / "json_vault/forever_memory.db"
SERVICES = {
    8310: ["python3", str(DIR / "mcp-servers/mcp_8310_bridge.py")],
    8321: ["python3", "-u", str(DIR / "mcp-servers/mesh_3d.py")],
    8323: ["python3", str(DIR / "mcp-servers/guard_hud_api.py")]
}
WHITELIST = ("astra_lean_master.py", "mcp_8310_bridge.py", "mesh_3d.py", "guard_hud_api.py", "hotspot_mesh_beacon.py")

def is_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) == 0

def get_temp_c():
    try:
        out = subprocess.check_output(["termux-battery-status"], timeout=2)
        return float(json.loads(out).get("temperature", 32.0))
    except Exception:
        return 32.0

def coolant_flush():
    gc.collect()
    out = subprocess.check_output(["ps", "-eo", "pid,args"], text=True)
    for line in out.splitlines()[1:]:
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and "python3" in parts[1]:
            pid, cmd = int(parts[0]), parts[1]
            if pid != os.getpid() and not any(w in cmd for w in WHITELIST):
                try: os.kill(pid, 9)
                except Exception: pass

coolant_flush()
while True:
    temp = get_temp_c()
    if subprocess.run(["pgrep", "-f", "[h]otspot_mesh_beacon.py"], stdout=subprocess.DEVNULL).returncode != 0:
        subprocess.Popen(["python3", str(DIR / "mcp-servers/hotspot_mesh_beacon.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for port, cmd in SERVICES.items():
        if not is_open(port):
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if DB.exists():
        try:
            c = sqlite3.connect(str(DB), timeout=5)
            c.execute("PRAGMA busy_timeout=5000;")
            c.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            c.execute("PRAGMA shrink_memory;")
            c.close()
        except Exception:
            pass
    gc.collect()
    time.sleep(25 if temp > 39.0 else 15)
