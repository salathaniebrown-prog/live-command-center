import glob, json, os, py_compile, shutil, socket, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
SLOTS_DIR = os.path.join(ROOT, "placement_slots")
REPOS = (ROOT, os.path.expanduser("~/astra-enterprise-core"), os.path.expanduser("~/alstra-workspace/live-command-center"))
os.makedirs(SLOTS_DIR, exist_ok=True)

REGISTRY = {
    "v": "v922-placement-engine",
    "slots": {
        "mesh3d_core": {"port": 8321, "component": "mesh_3d.py", "zone": "center-stage"},
        "hypermesh_hud": {"port": 8325, "component": "hypermesh_8325.html", "zone": "cockpit-frame"},
        "solar_sat_telemetry": {"port": 8371, "component": "v913_triple_solar_sat_mesh.py", "zone": "left-wing"},
        "7model_x402_pulse": {"port": 8373, "component": "v914_7model_x402_pulse.py", "zone": "right-wing"},
        "auto_dc_thermal": {"port": 8377, "component": "v918_auto_dc_thermal_engine.py", "zone": "bottom-rail"},
        "wal_failover": {"port": 8379, "component": "v919_wal_failover_guardian.py", "zone": "bottom-rail"},
        "vault_watchdog": {"port": 8380, "component": "v920_vault_22port_watchdog.py", "zone": "security-lock"},
        "full_potential_28": {"port": 8381, "component": "v921_full_potential_28port_engine.py", "zone": "top-banner"},
    },
    "placed_widgets": [],
    "placements_count": 0,
}

def sync_tri_repo(filename):
    src = os.path.join(SLOTS_DIR, filename)
    for r in REPOS[1:]:
        dst_dir = os.path.join(r, "placement_slots")
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(src, os.path.join(dst_dir, filename))
        if os.path.isdir(os.path.join(r, ".git")):
            subprocess.run(["git", "add", f"placement_slots/{filename}"], cwd=r, capture_output=True)
            subprocess.run(["git", "commit", "--allow-empty", "-m", f"v922: placed {filename}"], cwd=r, capture_output=True)

def scan_slots():
    while True:
        widgets = []
        for fp in sorted(glob.glob(os.path.join(SLOTS_DIR, "*.js"))):
            widgets.append({"name": os.path.basename(fp), "code": open(fp, encoding="utf-8", errors="replace").read()})
        for meta in REGISTRY["slots"].values():
            s = socket.socket(); s.settimeout(0.1)
            meta["live"] = (s.connect_ex(("127.0.0.1", meta["port"])) == 0)
            s.close()
        REGISTRY["placed_widgets"] = widgets
        REGISTRY["ts"] = time.strftime("%H:%M:%S")
        time.sleep(2)

class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        b = json.dumps(obj, indent=2).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)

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
        self._json(REGISTRY)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        name = os.path.basename(payload.get("name", "live_widget.js"))
        code = payload.get("code", "")
        fp = os.path.join(SLOTS_DIR, name)
        open(fp, "w", encoding="utf-8").write(code)
        if name.endswith(".py"):
            try:
                py_compile.compile(fp, doraise=True)
            except Exception as e:
                os.remove(fp)
                return self._json({"status": "REJECTED_SYNTAX", "error": str(e)}, 400)
        sync_tri_repo(name)
        REGISTRY["placements_count"] += 1
        self._json({"status": "PLACED_LIVE", "file": name, "tri_repo_synced": True, "count": REGISTRY["placements_count"]})

    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=scan_slots, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 8383), H).serve_forever()
