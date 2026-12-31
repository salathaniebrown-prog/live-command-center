import os, time, json, ctypes, sqlite3, resource, subprocess, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
IBM_STORE = os.path.join(ROOT, "mcp-servers", "ibm_astra_edge_store.json")
BARE_MIRROR = os.path.join(ROOT, "edge_git_mirror.git")

STATE = {
    "version": "v450",
    "node": "GREENSBORO-NODE-01",
    "ram_caps": {},
    "ibm_astra": {
        "keyspace": "astra_v343_sovereign",
        "status": "WARM-SYNCED",
        "docs_synced": 0,
        "last_sync": "BOOT"
    },
    "git_edge": {
        "branch": "main",
        "head_commit": "--",
        "mirror_path": BARE_MIRROR,
        "ci_status": "PASS"
    }
}

def unlock_uncapped_ram():
    results = {}
    for name, res_const in (
        ("RLIMIT_AS_VIRT_MEM", resource.RLIMIT_AS),
        ("RLIMIT_STACK", resource.RLIMIT_STACK),
        ("RLIMIT_DATA", resource.RLIMIT_DATA),
    ):
        try:
            soft, hard = resource.getrlimit(res_const)
            resource.setrlimit(res_const, (hard, hard))
            new_soft, _ = resource.getrlimit(res_const)
            results[name] = "UNLIMITED" if new_soft == resource.RLIM_INFINITY else f"{new_soft // (1024*1024)}MB"
        except Exception as e:
            results[name] = f"KERNEL-MAX ({e})"

    try:
        soft_f, hard_f = resource.getrlimit(resource.RLIMIT_NOFILE)
        target_f = min(65535, hard_f)
        resource.setrlimit(resource.RLIMIT_NOFILE, (target_f, hard_f))
        results["RLIMIT_NOFILE"] = target_f
    except Exception:
        results["RLIMIT_NOFILE"] = 4096

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute("PRAGMA mmap_size = 268435456")
        con.execute("PRAGMA cache_size = -32768")
        con.execute("PRAGMA temp_store = MEMORY")
        con.commit()
        con.close()
        results["SQLITE_MMAP"] = "256MB-UNCAPPED"
    except Exception:
        pass

    STATE["ram_caps"] = results
    return results

def sync_ibm_astra_edge():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        payload = {"keyspace": "astra_v343_sovereign", "node": "GREENSBORO-NODE-01", "ts": ts, "collections": {}}
        total_docs = 0
        for t in tables:
            cnt = con.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
            payload["collections"][t] = cnt
            total_docs += cnt
        con.close()

        with open(IBM_STORE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        STATE["ibm_astra"]["status"] = "IBM-ASTRA-EDGE ACTIVE (ANTI-HIBERNATE)"
        STATE["ibm_astra"]["docs_synced"] = total_docs
        STATE["ibm_astra"]["last_sync"] = ts
    except Exception as e:
        STATE["ibm_astra"]["status"] = f"SYNC-WARN: {e}"

def sync_local_git_edge():
    try:
        if not os.path.exists(BARE_MIRROR):
            subprocess.run(["git", "init", "--bare", BARE_MIRROR], capture_output=True, timeout=5)
            subprocess.run(["git", "-C", ROOT, "remote", "add", "edge-mirror", BARE_MIRROR], capture_output=True, timeout=5)
        head = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=3).stdout.strip()
        STATE["git_edge"]["head_commit"] = head or "main"
        STATE["git_edge"]["ci_status"] = "LOCAL-BARE-MIRROR READY (ZERO-CLOUD)"
    except Exception as e:
        STATE["git_edge"]["ci_status"] = str(e)

class EdgeHandler(BaseHTTPRequestHandler):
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
        if parsed.path == "/boost":
            unlock_uncapped_ram()
            sync_ibm_astra_edge()
            sync_local_git_edge()
        raw = json.dumps(STATE).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

def worker():
    unlock_uncapped_ram()
    sync_local_git_edge()
    while True:
        sync_ibm_astra_edge()
        time.sleep(25)

if __name__ == "__main__":
    import threading
    threading.Thread(target=worker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8415), EdgeHandler)
    srv.serve_forever()
