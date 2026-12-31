import ctypes, gc, json, os, socket, subprocess, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
MCP = REPO / "mcp-servers"
STAT = REPO / "static"
LOG_FILE = Path(os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")) / "edge_watchdog.log"
COUNT_FILE = STAT / "v513_sweep_count.txt"
MAX_RAM_PCT = 80.0
PORT_HINTS = {8080:"8080",8090:"8090",8099:"8099",8310:"git_bash_mcp",8321:"mesh_3d",8325:"8325",8330:"8330",8335:"8335",8340:"8340",8350:"8350",8355:"8355"}

def ram_stats():
    mem = dict()
    for ln in Path("/proc/meminfo").read_text().splitlines():
        k, v = ln.split(":", 1)
        mem[k.strip()] = int(v.strip().split()[0])
    tot = max(1, mem.get("MemTotal", 1))
    avail = mem.get("MemAvailable", 0)
    return round((1.0 - (avail / tot)) * 100.0, 1), round(avail / 1024.0, 1)

def find_script(hint):
    for p in sorted(MCP.glob("*.py")):
        if hint in p.name and "guard" not in p.name and "supervisor" not in p.name and "v51" not in p.name:
            return p
    return None

def sweep_lean():
    gc.collect()
    try: ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception: pass
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 5 * 1024 * 1024:
        LOG_FILE.write_bytes(LOG_FILE.read_bytes()[-1048576:])
    sweeps = (int(COUNT_FILE.read_text().strip()) if COUNT_FILE.exists() else 0) + 1
    COUNT_FILE.write_text(str(sweeps))
    used_pct, free_mb = ram_stats()
    healed = list()
    for port, hint in PORT_HINTS.items():
        ok = False
        try:
            with socket.create_connection(("localhost", port), timeout=0.12): ok = True
        except Exception: pass
        if not ok and used_pct < MAX_RAM_PCT:
            sc = find_script(hint)
            if sc:
                subprocess.Popen(["python3", str(sc)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                healed.append(port)
                used_pct, free_mb = ram_stats()
    out = {"pid": os.getpid(), "sweeps": sweeps, "healed": healed, "ram_pct": used_pct, "free_mb": free_mb, "gated": used_pct >= MAX_RAM_PCT, "ts": time.time()}
    (STAT / "v513_guard_state.json").write_text(json.dumps(out))
    return out

if __name__ == "__main__":
    print("V519_LEAN_SUPERVISOR:", sweep_lean())

# --- ASTRA v520 MIGRATED PM2 WORKERS (<80% RAM GATED) ---
def heal_migrated_workers():
    used_pct, _ = ram_stats()
    if used_pct >= MAX_RAM_PCT:
        return list()
    cfg = STAT / "v520_migrated_apps.json"
    if not cfg.exists():
        return list()
    apps = json.loads(cfg.read_text())
    ps = subprocess.check_output(["ps", "aux"], text=True)
    started = list()
    for name, cmd in apps.items():
        if used_pct >= MAX_RAM_PCT:
            break
        exe = cmd[0]
        if Path(exe).name not in ps and Path(exe).exists():
            run_cmd = (["python3"] + cmd) if exe.endswith(".py") else cmd
            subprocess.Popen(run_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            started.append(name)
            time.sleep(0.4)
            used_pct, _ = ram_stats()

    st_map = {k: ("ONLINE" if Path(v[0]).name in ps else "GATED (<80% RAM)") for k, v in apps.items()}
    (STAT / "v524_worker_status.json").write_text(json.dumps(st_map))
    return started
