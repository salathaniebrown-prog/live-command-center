import json, os, shutil, sqlite3, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPOS = (
    os.path.expanduser("~/projects/GIT-BASH"),
    os.path.expanduser("~/astra-enterprise-core"),
    os.path.expanduser("~/alstra-workspace/live-command-center"),
)

def datacenter_push():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    src = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
    for dst in (os.path.expanduser("~/astra-enterprise-core/mcp-servers"), os.path.expanduser("~/alstra-workspace/live-command-center/mcp-servers")):
        os.makedirs(dst, exist_ok=True)
        for fn in ("v913_triple_solar_sat_mesh.py", "v914_7model_x402_pulse.py", "v917_datacenter_push_bridge.py"):
            if os.path.exists(os.path.join(src, fn)):
                shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn))

    sealed = []
    for r in REPOS:
        if os.path.isdir(os.path.join(r, ".git")):
            subprocess.run(["git", "add", "mcp-servers/*.py", "scripts/*.sh"], cwd=r, capture_output=True)
            subprocess.run(["git", "commit", "--allow-empty", "-m", f"v917: in-port datacenter push ({ts})"], cwd=r, capture_output=True)
            subprocess.run(["git", "tag", "-f", "v917-dc-push"], cwd=r, capture_output=True)
            sealed.append(os.path.basename(r))

    return {"v": "v917", "status": "DC_PUSH_SEALED", "ts": ts, "repos_synced": sealed, "off_device_push": False}

class H(BaseHTTPRequestHandler):
    def _send(self, data):
        b = json.dumps(data, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)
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
            self._send(datacenter_push() if "push" in self.path else {"v": "v917", "ready": True})
    def do_POST(self): self._send(datacenter_push())
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("localhost", 8375), H).serve_forever()
