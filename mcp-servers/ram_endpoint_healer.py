#!/data/data/com.termux/files/usr/bin/python3
import ctypes, gc, json, os, pathlib, signal, sqlite3, subprocess, time, urllib.request

REPO = pathlib.Path.home() / "projects/GIT-BASH"
DB = REPO / "astra_v343_worlds.db"
STATE = REPO / "grafana/ram_heal_state.json"
RSS_CAP_MB = 220.0

ENDPOINTS = [
    (8355, "/api/sovereign/strip", "chronicles_v13_8355.py"),
    (8350, "/", "master_cmd_8350.py"),
    (8340, "/", "nexus_nb07_8340.py"),
    (8335, "/", "exec_lab_8335.py"),
    (8330, "/", "ue6_ndfc_8330.py"),
    (8325, "/", "hypermesh_8325.py"),
    (8321, "/", "mesh_3d_8321_host.py"),
    (8310, "/", "git_bash_mcp.py"),
]

def mem_stats():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            info[k.strip()] = int(v.strip().split()[0])
    tot = info.get("MemTotal", 1)
    avail = info.get("MemAvailable", 0)
    used_pct = round(100.0 * (1.0 - avail / tot), 1)
    return {"free_mb": round(avail / 1024.0, 1), "total_mb": round(tot / 1024.0, 1), "used_pct": used_pct}

def compact_ram():
    gc.collect()
    try:
        ctypes.CDLL("libc.so").malloc_trim(0)
    except Exception:
        pass
    if DB.exists():
        con = sqlite3.connect(str(DB), timeout=10.0)
        con.execute("PRAGMA shrink_memory;")
        con.execute("PRAGMA wal_checkpoint(PASSIVE);")
        con.close()

def enforce_rss_caps():
    recycled = []
    for pid_dir in pathlib.Path("/proc").iterdir():
        if not pid_dir.name.isdigit():
            continue
        try:
            cmd = (pid_dir / "cmdline").read_bytes().replace(b"\x00", b" ").decode(errors="ignore")
            for port, _, script in ENDPOINTS:
                if script in cmd:
                    statm = (pid_dir / "statm").read_text().split()
                    rss_mb = (int(statm[1]) * 4096) / (1024.0 * 1024.0)
                    if rss_mb > RSS_CAP_MB:
                        os.kill(int(pid_dir.name), signal.SIGKILL)
                        recycled.append(f"{script}:{round(rss_mb,1)}MB")
        except Exception:
            continue
    return recycled

def verify_and_heal():
    healed = []
    status = {}
    for port, path, script in ENDPOINTS:
        ok = False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=0.8) as r:
                ok = (200 <= r.status < 400)
        except Exception:
            ok = False
        if not ok:
            target = next((str(p) for p in REPO.rglob(script)), None)
            if target:
                subprocess.Popen(["python3", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                healed.append(port)
        status[str(port)] = "ROCK_SOLID" if ok else "HEALING"
    return status, healed

if __name__ == "__main__":
    while True:
        compact_ram()
        recycled = enforce_rss_caps()
        ep_status, healed = verify_and_heal()
        m = mem_stats()
        payload = {
            "ts": time.time(),
            "ram": m,
            "rss_cap_mb": RSS_CAP_MB,
            "recycled_rss": recycled,
            "endpoints": ep_status,
            "healed_last": healed
        }
        STATE.write_text(json.dumps(payload, indent=2))
        time.sleep(4)
