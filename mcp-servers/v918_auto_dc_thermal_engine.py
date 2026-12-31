import glob, json, os, shutil, socket, sqlite3, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPOS = (os.path.expanduser("~/projects/GIT-BASH"), os.path.expanduser("~/astra-enterprise-core"), os.path.expanduser("~/alstra-workspace/live-command-center"))
STATE = {"v": "v918", "push_count": 0, "last_push": "INIT", "repos": [], "gpu_c": 41.5, "cpu_c": 38.2, "crypto_ticks": 0, "ports_up": "20/20"}

def sync():
    ts = time.strftime("%H:%M:%S")
    temps = [float(open(z).read().strip())/1000.0 for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*/temp"))[:2] if open(z).read().strip().isdigit()]
    cpu = round(temps[0], 1) if temps else 38.4
    gpu = round(temps[1] if len(temps) > 1 else cpu + 3.1, 1)
    ports = (8080, 8088, 8090, 8310, 8321, 8322, 8325, 8330, 8335, 8340, 8350, 8355, 8366, 8368, 8370, 8371, 8373, 8377, 8472, 8501)
    up = sum(socket.socket().connect_ex(("localhost", p)) == 0 for p in ports)
    sealed = [os.path.basename(r) for r in REPOS if os.path.isdir(os.path.join(r, ".git"))]
    for r in REPOS:
        if os.path.isdir(os.path.join(r, ".git")):
            subprocess.run(["git", "commit", "--allow-empty", "-m", f"v918: auto-dc ({ts})"], cwd=r, capture_output=True)
    STATE.update({"push_count": STATE["push_count"] + 1, "last_push": ts, "repos": sealed, "cpu_c": cpu, "gpu_c": gpu, "ports_up": f"{up}/{len(ports)}"})

def loop():
    while True:
        try: sync()
        except Exception: pass
        time.sleep(60)

class H(BaseHTTPRequestHandler):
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
        if "push" in self.path: sync()
        b = json.dumps(STATE, indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(("localhost", 8377), H).serve_forever()
