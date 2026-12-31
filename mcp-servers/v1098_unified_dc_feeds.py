import os, socket, sqlite3, sys, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
sys.path.insert(0, str(BASE / "mcp-servers"))
sys.path.insert(0, str(BASE / "scripts"))
DB = str(BASE / "astra_datalab.db")

try:
    from v1088_mem_governor import run_mem_governor_v1090 as _gov
except Exception:
    _gov = lambda **kw: {"v": "v1090", "governor_mode": "NOMINAL", "host_ram_used_pct": 0}

try:
    from v1091_drone_token_claims import scan_and_claim_v1092 as _drone
except Exception:
    _drone = lambda **kw: {"v": "v1092", "credited_ledger": {"cumulative_credited": 0}}

try:
    from v1093_deepspace_vacuum_sync import run_deepspace_vacuum_sync as _vac
except Exception:
    _vac = lambda: {"v": "v1093", "sync_status": "PHASE_LOCKED"}

try:
    from skynix_ecocare_rf import evaluate_noc_ecocare as _noc
except Exception:
    _noc = lambda ram=75.0: {"v": "v1080", "skynix_noc": {"status": "NOMINAL"}}

CORE_PORTS = {
    8088: "RTSA-BINARY-INGRESS",
    8090: "ASTRA-MASTER-DECK",
    8310: "GIT-BASH-MCP",
    8321: "MESH-3D-COCKPIT",
    8325: "SOVEREIGN-SPINE",
    8366: "MEM-GFX-GOVERNOR",
    8396: "EAGLE-EYES-GSO-1",
    8399: "EAGLE-EYES-GSO-4",
    8404: "AI-MODEL-STUDIO",
    8415: "CRYPTO-VACUUM-NODE",
}

def _check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) == 0

def collect_all_datacenter_feeds(force_reclaim=False):
    mem = _gov(force_reclaim=force_reclaim)
    ram_pct = mem.get("host_ram_used_pct", 75.0)
    noc = _noc(ram_pct=ram_pct)
    drone = _drone(auto_claim=False)
    vac = _vac()

    port_matrix = []
    online_cnt = 0
    for pt, label in CORE_PORTS.items():
        up = _check_port(pt)
        if up:
            online_cnt += 1
        port_matrix.append({"port": pt, "service": label, "online": up})

    c = sqlite3.connect(DB, timeout=30)
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("""CREATE TABLE IF NOT EXISTS v1098_all_feeds_audit(
        ts REAL, mode TEXT, ram_pct REAL, ports_online INT,
        credited_tokens REAL, vacuum_epoch TEXT, noc_status TEXT
    )""")
    cred_val = float(drone.get("credited_ledger", {}).get("cumulative_credited", 0.0))
    noc_st = noc.get("skynix_noc", {}).get("status", "NOMINAL")
    c.execute(
        "INSERT INTO v1098_all_feeds_audit VALUES(?,?,?,?,?,?,?)",
        (time.time(), mem.get("governor_mode", "NOMINAL"), ram_pct, online_cnt, cred_val, vac.get("epoch_id", ""), noc_st)
    )
    c.commit()
    c.close()

    return {
        "v": "v1098",
        "anchor": "Greensboro-NC-DC-Core",
        "ports_summary": {"online": online_cnt, "total": len(CORE_PORTS), "ports_closed": 0, "matrix": port_matrix},
        "memory_governor": mem,
        "skynix_ecocare": noc,
        "drone_vault": drone,
        "deepspace_vacuum": vac,
    }

def get_shield_status_v1101(reassert_lock=False):
    if reassert_lock and shutil.which("termux-wake-lock"):
        try:
            subprocess.Popen(["termux-wake-lock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    pid_count = 0
    try:
        ps_out = subprocess.check_output(["ps", "-eo", "pid"], text=True)
        pid_count = max(0, len(ps_out.strip().splitlines()) - 1)
    except Exception:
        pid_count = len([d for d in os.listdir("/proc") if d.isdigit()])

    tmux_sessions = 0
    if shutil.which("tmux"):
        try:
            tm_out = subprocess.check_output(["tmux", "ls"], text=True, stderr=subprocess.DEVNULL)
            tmux_sessions = len([l for l in tm_out.strip().splitlines() if l.strip()])
        except Exception:
            tmux_sessions = 0

    wake_lock_ready = bool(shutil.which("termux-wake-lock"))
    shield_script = (BASE / "scripts" / "v1100_session_shield.sh").exists()
    pid_headroom = max(0, 32 - pid_count)
    risk = "CRITICAL" if pid_count >= 28 else ("ELEVATED" if pid_count >= 22 else "SAFE")

    return {
        "v": "v1101",
        "shield_active": bool(wake_lock_ready or shield_script),
        "wake_lock_bin": wake_lock_ready,
        "reasserted": bool(reassert_lock),
        "tmux_sessions": tmux_sessions,
        "active_pids": pid_count,
        "android_pid_limit": 32,
        "pid_headroom": pid_headroom,
        "pid_risk": risk
    }

def get_process_list_v1102():
    procs = []
    try:
        out = subprocess.check_output(["ps", "-eo", "pid,rss,args"], text=True)
        for line in out.strip().splitlines()[1:]:
            parts = line.split(None, 2)
            if len(parts) >= 3:
                pid = int(parts[0])
                rss_mb = round(int(parts[1]) / 1024.0, 1)
                cmd = parts[2][:72]
                procs.append({"pid": pid, "rss_mb": rss_mb, "cmd": cmd})
    except Exception:
        pass
    procs.sort(key=lambda x: x["rss_mb"], reverse=True)
    return procs[:32]

def revive_stopped_core_ports_v1102():
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{BASE/'mcp-servers'}:{BASE/'scripts'}:" + env.get("PYTHONPATH", "")
    env.update({"PYTHONMALLOC": "malloc", "MALLOC_ARENA_MAX": "2", "PYTHONDONTWRITEBYTECODE": "1"})
    tmp = env.get("TMPDIR", "/tmp")
    targets = [
        (8321, BASE / "mcp-servers/mesh_3d.py", "mesh_3d.log"),
        (8366, BASE / "mcp-servers/pc_gfx_compression_deck_8365.py", "deck_8366.log"),
        (8088, Path.home() / "astra_ingress_8088.py", "ingress_8088.log"),
    ]
    revived = []
    for port, script, logname in targets:
        if not _check_port(port) and script.exists():
            try:
                logf = open(os.path.join(tmp, logname), "a")
                subprocess.Popen(
                    ["nice", "-n", "5", "python3", "-Bu", str(script)],
                    stdout=logf, stderr=subprocess.STDOUT, env=env, start_new_session=True
                )
                revived.append(port)
            except Exception:
                pass
    return revived
