import os, gc, time, json, ctypes, signal, sqlite3, subprocess, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")

PROFILES = {
    "STRICT": {"floor_mb": 720.0, "gc_gen0": 250, "sqlite_cache_kb": -2000, "desc": "Aggressive AI RAM Clamp (Max Free RAM)"},
    "NOMINAL": {"floor_mb": 550.0, "gc_gen0": 500, "sqlite_cache_kb": -4000, "desc": "Balanced AI Autonomous Governor"},
    "TURBO": {"floor_mb": 380.0, "gc_gen0": 900, "sqlite_cache_kb": -12000, "desc": "High-Throughput Model Cache Mode"},
}

STATE = {
    "version": "v448",
    "node": "GREENSBORO-NODE-01",
    "ai_mode": "NOMINAL",
    "floor_mb": 550.0,
    "ram_total_mb": 0.0,
    "ram_avail_mb": 0.0,
    "ram_used_pct": 0.0,
    "psi_some_avg10": 0.0,
    "ai_decision": "INITIALIZING",
    "actions_taken": 0,
    "ndfc_fabric": {
        "vni_range": "50101-50102",
        "active_pods": 2,
        "evpn_status": "SYNCED",
        "last_vni_sync": "BOOT"
    }
}

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v448_ai_ram_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            ai_mode TEXT,
            ram_avail_mb REAL,
            ram_used_pct REAL,
            psi_avg10 REAL,
            decision TEXT,
            reclaimed_mb REAL
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v448_ndfc_fabric_sync (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            k8s_replicas INTEGER,
            dra_profile TEXT,
            ndfc_vni_span TEXT,
            fabric_status TEXT
        )
    """)
    con.commit()
    con.close()

def read_mem_and_psi():
    tot, avail, used_pct = 8192.0, 4096.0, 50.0
    if os.path.exists("/proc/meminfo"):
        info = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                p = line.split()
                if len(p) >= 2:
                    info[p[0].rstrip(":")] = float(p[1]) / 1024.0
        tot = info.get("MemTotal", 1.0)
        avail = info.get("MemAvailable", info.get("MemFree", 0.0))
        used_pct = round(((tot - avail) / max(tot, 1.0)) * 100.0, 1)

    psi10 = 0.0
    if os.path.exists("/proc/pressure/memory"):
        try:
            with open("/proc/pressure/memory", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("some"):
                        for tok in line.split():
                            if tok.startswith("avg10="):
                                psi10 = float(tok.split("=", 1)[1])
        except Exception:
            pass

    STATE["ram_total_mb"] = round(tot, 1)
    STATE["ram_avail_mb"] = round(avail, 1)
    STATE["ram_used_pct"] = used_pct
    STATE["psi_some_avg10"] = psi10
    return avail, used_pct, psi10

def apply_ai_ram_control(force_reason=""):
    prof = PROFILES[STATE["ai_mode"]]
    STATE["floor_mb"] = prof["floor_mb"]
    gc.set_threshold(prof["gc_gen0"], 10, 10)

    before_avail, used_pct, psi10 = read_mem_and_psi()
    need_reclaim = bool(force_reason) or (before_avail < prof["floor_mb"]) or (used_pct >= 74.0) or (psi10 >= 12.0)

    if not need_reclaim:
        STATE["ai_decision"] = f"HOLD ({STATE['ai_mode']}) — {before_avail}MB free >= {prof['floor_mb']}MB floor"
        return STATE

    # 1. Local Python & native glibc malloc_trim(0)
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass

    # 2. SQLite WAL checkpoint & cache clamp
    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(f"PRAGMA cache_size={prof['sqlite_cache_kb']}")
        con.execute("PRAGMA shrink_memory")
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.commit()
        con.close()
    except Exception:
        pass

    # 3. Trigger :8385 memory reclaimer & notify :8395 hardware router
    try:
        urllib.request.urlopen("http://localhost:8385/reclaim", timeout=1.2).read()
    except Exception:
        pass
    try:
        urllib.request.urlopen("http://localhost:8395/route?task=AI-RAM-CLAMP", timeout=1.0).read()
    except Exception:
        pass

    # 4. In STRICT mode, recycle secondary non-core UI workers if RAM remains below floor
    recycled = []
    if STATE["ai_mode"] == "STRICT" and before_avail < prof["floor_mb"]:
        for script in ("nexus_nb07_8340.py", "astra_lab_8335.py"):
            bracket = "[" + script[0] + "]" + script[1:]
            res = subprocess.run(["pgrep", "-f", bracket], capture_output=True, text=True)
            for pid_str in res.stdout.splitlines():
                if pid_str.strip().isdigit():
                    try:
                        os.kill(int(pid_str.strip()), signal.SIGTERM)
                        recycled.append(script)
                    except Exception:
                        pass

    after_avail, after_pct, after_psi = read_mem_and_psi()
    delta = round(max(0.0, after_avail - before_avail), 1)
    reason = force_reason or f"LOW-RAM({before_avail}MB<{prof['floor_mb']}MB)"
    extra = f" + parked {','.join(recycled)}" if recycled else ""
    decision = f"AI-CLAMP [{STATE['ai_mode']}] {reason} -> +{delta}MB freed ({after_avail}MB free){extra}"

    STATE["ai_decision"] = decision
    STATE["actions_taken"] += 1

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(
            "INSERT INTO v448_ai_ram_actions (ts, ai_mode, ram_avail_mb, ram_used_pct, psi_avg10, decision, reclaimed_mb) VALUES (?,?,?,?,?,?,?)",
            (time.strftime("%Y-%m-%d %H:%M:%S"), STATE["ai_mode"], after_avail, after_pct, after_psi, decision, delta)
        )
        con.execute("DELETE FROM v448_ai_ram_actions WHERE id NOT IN (SELECT id FROM v448_ai_ram_actions ORDER BY id DESC LIMIT 100)")
        con.commit()
        con.close()
    except Exception:
        pass

    return STATE

LAST_REPLICAS = -1

def sync_k8s_to_ndfc():
    global LAST_REPLICAS
    try:
        raw = urllib.request.urlopen("http://localhost:8400/", timeout=1.0).read().decode()
        k8s = json.loads(raw)
        reps = int(k8s.get("replicas", 2))
        dra = k8s.get("dra_claim_profile", "mig-2g.12gb-cdi")
        vni_span = f"VNI-50101..50{100 + reps}"
        STATE["ndfc_fabric"] = {
            "vni_range": vni_span,
            "active_pods": reps,
            "evpn_status": f"NDFC-9000V SYNCED ({dra})",
            "last_vni_sync": time.strftime("%H:%M:%S")
        }
        if reps != LAST_REPLICAS:
            LAST_REPLICAS = reps
            con = sqlite3.connect(DB_PATH, timeout=5)
            con.execute(
                "INSERT INTO v448_ndfc_fabric_sync (ts, k8s_replicas, dra_profile, ndfc_vni_span, fabric_status) VALUES (?,?,?,?,?)",
                (time.strftime("%Y-%m-%d %H:%M:%S"), reps, dra, vni_span, "PROVISIONED")
            )
            con.execute("DELETE FROM v448_ndfc_fabric_sync WHERE id NOT IN (SELECT id FROM v448_ndfc_fabric_sync ORDER BY id DESC LIMIT 80)")
            con.commit()
            con.close()
    except Exception:
        pass

def governor_loop():
    init_db()
    while True:
        apply_ai_ram_control("")
        sync_k8s_to_ndfc()
        time.sleep(6)

class GovHandler(BaseHTTPRequestHandler):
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

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/mode":
            m = (qs.get("set") or ["NOMINAL"])[0].upper()
            if m in PROFILES:
                STATE["ai_mode"] = m
                apply_ai_ram_control(f"MODE-SWITCH->{m}")
        elif parsed.path == "/clamp":
            apply_ai_ram_control("MANUAL-AI-CLAMP")
        else:
            read_mem_and_psi()

        raw = json.dumps(STATE).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

if __name__ == "__main__":
    import threading
    threading.Thread(target=governor_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8405), GovHandler)
    srv.serve_forever()
