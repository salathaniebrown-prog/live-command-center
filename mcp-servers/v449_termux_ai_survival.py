import os, time, json, sqlite3, subprocess, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
ALSTRA_DIR = os.path.expanduser("~/alstra-workspace")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")

STATE = {
    "version": "v449",
    "node": "GREENSBORO-NODE-01",
    "wake_lock": "ASSERTED",
    "tmux_session": "CHECKING",
    "alstra_linked": os.path.exists(ALSTRA_DIR),
    "child_proc_count": 0,
    "safe_proc_ceiling": 18,
    "top_rss_procs": [],
    "survival_score": 100,
    "last_shield_action": "BOOT-SHIELD-ACTIVE"
}

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v449_termux_survival_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            child_procs INTEGER,
            survival_score INTEGER,
            wake_lock TEXT,
            action TEXT
        )
    """)
    con.commit()
    con.close()

def assert_wakelock_and_tmux():
    try:
        subprocess.run(["termux-wake-lock"], capture_output=True, timeout=2)
        STATE["wake_lock"] = "LOCKED (CPU+WIFI)"
    except Exception:
        STATE["wake_lock"] = "FALLBACK-HEARTBEAT"

    try:
        res = subprocess.run(["tmux", "has-session", "-t", "astra_elite_guard"], capture_output=True, timeout=2)
        if res.returncode == 0:
            STATE["tmux_session"] = "astra_elite_guard [PERSISTENT]"
        else:
            guard = os.path.expanduser("~/astra_elite_overnight_guard.sh")
            if os.path.exists(guard):
                subprocess.Popen(["tmux", "new-session", "-d", "-s", "astra_elite_guard", f"bash {guard}"], start_new_session=True)
                STATE["tmux_session"] = "astra_elite_guard [RESPAWNED]"
            else:
                STATE["tmux_session"] = "NO-GUARD-SCRIPT"
    except Exception:
        STATE["tmux_session"] = "TMUX-STANDBY"

def scan_termux_processes():
    procs = []
    if os.path.exists("/proc"):
        for pid_str in os.listdir("/proc"):
            if not pid_str.isdigit():
                continue
            statm = f"/proc/{pid_str}/statm"
            cmdf = f"/proc/{pid_str}/cmdline"
            try:
                rss_pages = int(open(statm, "r").read().split()[1])
                rss_mb = round((rss_pages * 4096) / (1024.0 * 1024.0), 1)
                raw_cmd = open(cmdf, "rb").read().replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
                if not raw_cmd:
                    continue
                short_cmd = os.path.basename(raw_cmd.split()[0])
                if len(raw_cmd.split()) > 1:
                    short_cmd += " " + os.path.basename(raw_cmd.split()[-1])
                procs.append({"pid": int(pid_str), "rss_mb": rss_mb, "cmd": short_cmd[:42]})
            except Exception:
                pass
    procs.sort(key=lambda x: x["rss_mb"], reverse=True)
    STATE["child_proc_count"] = len(procs)
    STATE["top_rss_procs"] = procs[:6]
    return procs

def shield_cycle(force_reclaim=False):
    assert_wakelock_and_tmux()
    procs = scan_termux_processes()
    cnt = len(procs)
    score = 100
    actions = ["wake-lock"]

    if cnt > STATE["safe_proc_ceiling"]:
        score -= min(35, (cnt - STATE["safe_proc_ceiling"]) * 4)
        actions.append(f"proc-cap-alert({cnt}/{STATE['safe_proc_ceiling']})")

    if force_reclaim or cnt > STATE["safe_proc_ceiling"]:
        try:
            urllib.request.urlopen("http://localhost:8405/clamp", timeout=1.2).read()
            actions.append("v448-ai-clamp")
        except Exception:
            pass
        try:
            urllib.request.urlopen("http://localhost:8385/reclaim", timeout=1.2).read()
            actions.append("v444-trim")
        except Exception:
            pass

    # Keep Alstra + Astra workspace sync heartbeat alive
    if os.path.exists(ALSTRA_DIR):
        hb = os.path.join(ALSTRA_DIR, ".astra_alstra_heartbeat")
        with open(hb, "w", encoding="utf-8") as f:
            f.write(f"SYNCED @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        actions.append("alstra-sync")

    STATE["survival_score"] = max(40, score)
    STATE["last_shield_action"] = " + ".join(actions) + f" @ {time.strftime('%H:%M:%S')}"

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(
            "INSERT INTO v449_termux_survival_log (ts, child_procs, survival_score, wake_lock, action) VALUES (?,?,?,?,?)",
            (time.strftime("%Y-%m-%d %H:%M:%S"), cnt, STATE["survival_score"], STATE["wake_lock"], STATE["last_shield_action"])
        )
        con.execute("DELETE FROM v449_termux_survival_log WHERE id NOT IN (SELECT id FROM v449_termux_survival_log ORDER BY id DESC LIMIT 100)")
        con.commit()
        con.close()
    except Exception:
        pass

    return dict(STATE)

class SurvivalHandler(BaseHTTPRequestHandler):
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

        if self.path.startswith("/shield"):
            res = shield_cycle(force_reclaim=True)
        else:
            scan_termux_processes()
            res = dict(STATE)
        raw = json.dumps(res).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

def loop_worker():
    init_db()
    while True:
        shield_cycle(force_reclaim=False)
        time.sleep(20)

if __name__ == "__main__":
    import threading
    threading.Thread(target=loop_worker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8410), SurvivalHandler)
    srv.serve_forever()
