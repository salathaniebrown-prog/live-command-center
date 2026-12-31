import os, shutil, time, hashlib, sqlite3, subprocess, urllib.request, json

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")
PC_BRIDGE = os.environ.get("PC_WORKER_URL", "http://192.168.1.100:8500")
_last_db_write = 0

def init_db():
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS proc_snapshots (ts INTEGER, cpu_pct REAL, ram_used REAL, ram_tot REAL, disk_free REAL, merkle TEXT);")
    conn.commit()
    conn.close()

def repo_merkle_root():
    hashes = []
    for r in ["~/projects/GIT-BASH", "~/astra-enterprise-core", "~/alstra-workspace/live-command-center"]:
        p = os.path.expanduser(r)
        if os.path.isdir(os.path.join(p, ".git")):
            try:
                out = subprocess.check_output(["git", "-C", p, "rev-parse", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
                hashes.append(out)
            except Exception:
                pass
    raw = "|".join(hashes) if hashes else str(time.time())
    return hashlib.sha256(raw.encode()).hexdigest(), len(hashes)

def check_pc_bridge():
    try:
        req = urllib.request.urlopen(PC_BRIDGE + "/health", timeout=0.4)
        return req.status == 200
    except Exception:
        return False

def get_real_state():
    global _last_db_write
    info = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                p = line.split()
                if len(p) >= 2: info[p[0].rstrip(":")] = int(p[1])
    except Exception:
        pass
    tot_ram = round(info.get("MemTotal", 0) / 1048576, 2)
    avail_ram = round(info.get("MemAvailable", info.get("MemFree", 0)) / 1048576, 2)
    used_ram = round(max(0.0, tot_ram - avail_ram), 2)

    cores = os.cpu_count() or 1
    try: l1 = os.getloadavg()[0]
    except Exception: l1 = 0.0
    cpu_pct = round(min(100.0, (l1 / cores) * 100), 1)

    st = shutil.disk_usage(os.path.expanduser("~"))
    disk_free = round(st.free / (1024 ** 3), 2)
    disk_tot = round(st.total / (1024 ** 3), 2)

    merkle, repo_cnt = repo_merkle_root()
    pc_online = check_pc_bridge()

    now = int(time.time())
    if now - _last_db_write >= 60:
        try:
            init_db()
            c = sqlite3.connect(DB_PATH, timeout=3)
            c.execute("INSERT INTO proc_snapshots VALUES (?,?,?,?,?,?);", (now, cpu_pct, used_ram, tot_ram, disk_free, merkle))
            c.commit(); c.close()
            _last_db_write = now
        except Exception:
            pass

    return {
        "cpu_pct": cpu_pct, "cores": cores, "load_1m": round(l1, 2),
        "ram_used": used_ram, "ram_tot": tot_ram, "ram_avail": avail_ram,
        "disk_free": disk_free, "disk_tot": disk_tot,
        "merkle": merkle, "repos": repo_cnt, "pc_online": pc_online,
        "bridge_url": PC_BRIDGE, "ts": time.strftime("%H:%M:%S")
    }

def get_wal_history(limit=10):
    try:
        init_db()
        c = sqlite3.connect(DB_PATH, timeout=3)
        rows = c.execute("SELECT ts, cpu_pct, ram_used, ram_tot, disk_free, merkle FROM proc_snapshots ORDER BY ts DESC LIMIT ?;", (limit,)).fetchall()
        c.close()
        return [{"time": time.strftime("%H:%M:%S", time.localtime(r[0])), "cpu_pct": r[1], "ram_used": r[2], "ram_tot": r[3], "disk_free": r[4], "merkle": r[5][:12]} for r in rows]
    except Exception as e:
        return [{"error": str(e)}]

def dispatch_task(py_code):
    if check_pc_bridge():
        req = urllib.request.Request(PC_BRIDGE + "/run", data=json.dumps({"code": py_code}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=65) as r:
            out = json.loads(r.read().decode())
            out["executed_on"] = "PC_WORKER"
            return out
    res = subprocess.run(["python3", "-c", py_code], capture_output=True, text=True, timeout=30)
    return {"ok": res.returncode == 0, "stdout": res.stdout, "stderr": res.stderr, "executed_on": "TERMUX_LOCAL"}

def get_crypto_settlement():
    try:
        init_db()
        c = sqlite3.connect(DB_PATH, timeout=3)
        cnt = c.execute("SELECT COUNT(*) FROM proc_snapshots;").fetchone()[0] or 0
        row = c.execute("SELECT ts, cpu_pct, merkle FROM proc_snapshots ORDER BY ts DESC LIMIT 1;").fetchone()
        c.close()
        last_mk = row[2][:12] if row and row[2] else "GENESIS"
        credits = round(cnt * 0.42 + ((row[1] if row else 10.0) * 0.015), 3)
        return {
            "v": "v947-settlement", "port": 8396, "chain": "ASTRA-BASE-L2-LOCAL",
            "block_height": 1000 + cnt, "confirmed_txs": cnt,
            "astra_credits": credits, "last_merkle": last_mk,
            "status": "CONFIRMED", "ts": time.strftime("%H:%M:%S")
        }
    except Exception as e:
        return {"v": "v947-settlement", "port": 8396, "status": "INIT", "error": str(e)}

def get_crypto_settlement():
    try:
        init_db()
        c = sqlite3.connect(DB_PATH, timeout=3)
        cnt = c.execute("SELECT COUNT(*) FROM proc_snapshots;").fetchone()[0] or 0
        row = c.execute("SELECT ts, cpu_pct, merkle FROM proc_snapshots ORDER BY ts DESC LIMIT 1;").fetchone()
        c.close()
        last_mk = row[2][:12] if row and row[2] else "GENESIS"
        credits = round(cnt * 0.42 + ((row[1] if row else 10.0) * 0.015), 3)
        return {
            "v": "v947-settlement", "port": 8396, "chain": "ASTRA-BASE-L2-LOCAL",
            "block_height": 1000 + cnt, "confirmed_txs": cnt,
            "astra_credits": credits, "last_merkle": last_mk,
            "status": "CONFIRMED", "ts": time.strftime("%H:%M:%S")
        }
    except Exception as e:
        return {"v": "v947-settlement", "port": 8396, "status": "INIT", "error": str(e)}
