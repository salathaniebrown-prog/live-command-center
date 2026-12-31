import os, glob, time, json, sqlite3, subprocess, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
BASE = os.path.join(ROOT, "mcp-servers")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
BARE_MIRROR = os.path.join(ROOT, "edge_git_mirror.git")
BACKUP_DIR = os.path.join(ROOT, "backups")
ENV_FILE = os.path.join(ROOT, ".env.astra")
REPLICA_JSON = os.path.join(BASE, "ibm_astra_franchise_replica.json")

os.makedirs(BACKUP_DIR, exist_ok=True)

STATE = {
    "version": "v451-FRANCHISE",
    "node": "GREENSBORO-NODE-01",
    "ibm_mode": "EDGE-REPLICA",
    "ibm_status": "READY",
    "collections_synced": 0,
    "records_synced": 0,
    "git_mirror_status": "READY",
    "latest_bundle": "--",
    "head_sha": "--",
    "last_franchise_sync": "BOOT"
}

def load_astra_env():
    cfg = {
        "endpoint": os.environ.get("ASTRA_DB_API_ENDPOINT", "").strip(),
        "token": os.environ.get("ASTRA_DB_APPLICATION_TOKEN", "").strip(),
        "keyspace": os.environ.get("ASTRA_DB_KEYSPACE", "astra_v343_sovereign").strip()
    }
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k == "ASTRA_DB_API_ENDPOINT" and v:
                    cfg["endpoint"] = v
                elif k == "ASTRA_DB_APPLICATION_TOKEN" and v:
                    cfg["token"] = v
                elif k == "ASTRA_DB_KEYSPACE" and v:
                    cfg["keyspace"] = v
    return cfg

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v451_franchise_sync_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            ibm_mode TEXT,
            collections_synced INTEGER,
            records_synced INTEGER,
            git_head TEXT,
            bundle_file TEXT,
            status TEXT
        )
    """)
    con.commit()
    con.close()

def run_ibm_astra_sync():
    cfg = load_astra_env()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    con = sqlite3.connect(DB_PATH, timeout=5)
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    snapshot = {"keyspace": cfg["keyspace"], "node": "GREENSBORO-NODE-01", "ts": ts, "tables": {}}
    total_recs = 0
    for t in tables:
        cur = con.execute(f"SELECT * FROM [{t}] ORDER BY 1 DESC LIMIT 25")
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        cnt = con.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
        snapshot["tables"][t] = {"total_rows": cnt, "sample": rows}
        total_recs += cnt
    con.close()

    with open(REPLICA_JSON, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, default=str)

    if cfg["endpoint"] and cfg["token"]:
        STATE["ibm_mode"] = "IBM-ASTRA-CLOUD-API"
        try:
            url = cfg["endpoint"].rstrip("/") + f"/api/json/v1/{cfg['keyspace']}"
            req = urllib.request.Request(
                url,
                data=json.dumps({"findCollections": {}}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Token": cfg["token"]},
                method="POST"
            )
            urllib.request.urlopen(req, timeout=4.0).read()
            STATE["ibm_status"] = f"CLOUD-API HEARTBEAT OK ({len(tables)} collections)"
        except Exception as e:
            STATE["ibm_status"] = f"LOCAL-REPLICA SAVED (API: {str(e)[:45]})"
    else:
        STATE["ibm_mode"] = "SOVEREIGN-EDGE-REPLICA"
        STATE["ibm_status"] = f"EDGE-REPLICA VERIFIED ({len(tables)} collections)"

    STATE["collections_synced"] = len(tables)
    STATE["records_synced"] = total_recs
    return len(tables), total_recs

def run_local_git_mirror_and_bundle():
    if not os.path.exists(BARE_MIRROR):
        subprocess.run(["git", "init", "--bare", BARE_MIRROR], capture_output=True, timeout=5)
    remotes = subprocess.run(["git", "-C", ROOT, "remote"], capture_output=True, text=True, timeout=3).stdout.splitlines()
    if "edge-mirror" not in remotes:
        subprocess.run(["git", "-C", ROOT, "remote", "add", "edge-mirror", BARE_MIRROR], capture_output=True, timeout=5)

    push_res = subprocess.run(["git", "-C", ROOT, "push", "edge-mirror", "main"], capture_output=True, text=True, timeout=10)
    head = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=3).stdout.strip() or "main"

    bname = f"astra_franchise_main_{time.strftime('%Y%m%d_%H%M%S')}.bundle"
    bpath = os.path.join(BACKUP_DIR, bname)
    subprocess.run(["git", "-C", ROOT, "bundle", "create", bpath, "main"], capture_output=True, timeout=10)

    bundles = sorted(glob.glob(os.path.join(BACKUP_DIR, "astra_franchise_main_*.bundle")))
    for old in bundles[:-5]:
        try:
            os.remove(old)
        except Exception:
            pass

    STATE["head_sha"] = head
    STATE["latest_bundle"] = bname
    STATE["git_mirror_status"] = "MIRRORED + BUNDLED (LOCAL-ONLY)" if push_res.returncode == 0 else "BUNDLED (LOCAL-ONLY)"
    return head, bname

def full_franchise_sync():
    cols, recs = run_ibm_astra_sync()
    head, bname = run_local_git_mirror_and_bundle()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    STATE["last_franchise_sync"] = ts
    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(
            "INSERT INTO v451_franchise_sync_log (ts, ibm_mode, collections_synced, records_synced, git_head, bundle_file, status) VALUES (?,?,?,?,?,?,?)",
            (ts, STATE["ibm_mode"], cols, recs, head, bname, f"{STATE['ibm_status']} | {STATE['git_mirror_status']}")
        )
        con.execute("DELETE FROM v451_franchise_sync_log WHERE id NOT IN (SELECT id FROM v451_franchise_sync_log ORDER BY id DESC LIMIT 80)")
        con.commit()
        con.close()
    except Exception:
        pass
    return dict(STATE)

class FranchiseHandler(BaseHTTPRequestHandler):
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
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/set_astra":
            ep = (qs.get("endpoint") or [""])[0].strip()
            tok = (qs.get("token") or [""])[0].strip()
            with open(ENV_FILE, "w", encoding="utf-8") as f:
                f.write(f"ASTRA_DB_API_ENDPOINT={ep}\nASTRA_DB_APPLICATION_TOKEN={tok}\nASTRA_DB_KEYSPACE=astra_v343_sovereign\n")
            res = full_franchise_sync()
        elif parsed.path == "/sync":
            res = full_franchise_sync()
        else:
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
        full_franchise_sync()
        time.sleep(900)

if __name__ == "__main__":
    import threading
    threading.Thread(target=loop_worker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8420), FranchiseHandler)
    srv.serve_forever()
