import json, time, subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path.home() / "projects" / "GIT-BASH"
HTTPServer.allow_reuse_address = True

def safe_git_commit(msg):
    lock = ROOT / ".git" / "index.lock"
    if lock.exists():
        lock.unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A"], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    res = subprocess.run(
        ["git", "commit", "--allow-empty", "-m", msg],
        cwd=str(ROOT), capture_output=True, text=True
    )
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT), capture_output=True, text=True)
    return {"ok": res.returncode == 0, "commit": rev.stdout.strip(), "msg": msg}

class VaultHandler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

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

        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"status": "ONLINE", "port": 8330}).encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="ignore")
        note = f"v600: industrial AI & AR twin seal {int(time.time())}"
        if raw:
            try:
                d = json.loads(raw)
                if d.get("message") or d.get("note"):
                    note = str(d.get("message") or d.get("note"))[:120]
            except Exception:
                pass
        out = safe_git_commit(note)
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(out).encode())

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8330), VaultHandler).serve_forever()
