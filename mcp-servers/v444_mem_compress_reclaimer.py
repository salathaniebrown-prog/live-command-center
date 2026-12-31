import os, gc, time, json, ctypes, shutil, sqlite3, subprocess, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
PS1_PATH = os.path.join(ROOT, "mcp-servers", "v444_mem_reclaimer.ps1")

STATS = {
    "version": "v444",
    "platform": "WINDOWS-PS" if os.name == "nt" else "TERMUX-ARM64-ZRAM",
    "ram_total_mb": 0.0,
    "ram_avail_mb": 0.0,
    "ram_used_pct": 0.0,
    "zram_swap_used_mb": 0.0,
    "reclaim_runs": 0,
    "last_reclaimed_mb": 0.0,
    "last_action": "STANDBY",
    "ps1_ready": os.path.exists(PS1_PATH)
}

def read_mem():
    if os.path.exists("/proc/meminfo"):
        info = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = float(parts[1]) / 1024.0
        tot = info.get("MemTotal", 1.0)
        avail = info.get("MemAvailable", info.get("MemFree", 0.0))
        swap_tot = info.get("SwapTotal", 0.0)
        swap_free = info.get("SwapFree", 0.0)
        used_pct = round(((tot - avail) / max(tot, 1.0)) * 100.0, 1)
        STATS["ram_total_mb"] = round(tot, 1)
        STATS["ram_avail_mb"] = round(avail, 1)
        STATS["ram_used_pct"] = used_pct
        STATS["zram_swap_used_mb"] = round(max(0.0, swap_tot - swap_free), 1)
    return STATS["ram_avail_mb"], STATS["ram_used_pct"]

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v444_ram_reclaims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            platform TEXT,
            used_pct_before REAL,
            avail_mb_after REAL,
            reclaimed_mb REAL,
            action TEXT
        )
    """)
    con.commit()
    con.close()

def execute_reclaim(reason="AUTO-THRESHOLD"):
    before_avail, before_pct = read_mem()
    gc.collect()
    try:
        libc = ctypes.CDLL("libc.so.6")
        libc.malloc_trim(0)
    except Exception:
        pass

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute("PRAGMA shrink_memory")
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.commit()
        con.close()
    except Exception:
        pass

    ps_note = ""
    if os.name == "nt" or shutil.which("powershell.exe"):
        try:
            ps_bin = shutil.which("powershell.exe") or "powershell.exe"
            subprocess.Popen([ps_bin, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1_PATH])
            ps_note = " + PS1 Get-MMAgent launched"
        except Exception:
            pass

    after_avail, _ = read_mem()
    delta = round(max(0.0, after_avail - before_avail), 1)
    STATS["reclaim_runs"] += 1
    STATS["last_reclaimed_mb"] = delta
    STATS["last_action"] = f"{reason} @ {time.strftime('%H:%M:%S')}{ps_note}"

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(
            "INSERT INTO v444_ram_reclaims (ts, platform, used_pct_before, avail_mb_after, reclaimed_mb, action) VALUES (?,?,?,?,?,?)",
            (time.strftime("%Y-%m-%d %H:%M:%S"), STATS["platform"], before_pct, after_avail, delta, STATS["last_action"])
        )
        con.execute("DELETE FROM v444_ram_reclaims WHERE id NOT IN (SELECT id FROM v444_ram_reclaims ORDER BY id DESC LIMIT 100)")
        con.commit()
        con.close()
    except Exception:
        pass

    return dict(STATS)

class MemHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/reclaim":
            res = execute_reclaim("MANUAL-TRIGGER")
        else:
            read_mem()
            res = dict(STATS)
        raw = json.dumps(res).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

def monitor_loop():
    init_db()
    while True:
        _, used_pct = read_mem()
        if used_pct >= 74.0:
            execute_reclaim(f"AI-GUARD({used_pct}%)")
        time.sleep(15)

if __name__ == "__main__":
    import threading
    threading.Thread(target=monitor_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8385), MemHandler)
    srv.serve_forever()
