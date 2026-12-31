import os, time, json, socket, sqlite3, threading, importlib.util
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
PLUGIN_DIR = ROOT / "mcp-servers" / "plugins_v623"
PORTS = (8321, 8310, 8330, 8335, 8090, 8381, 8389)
ThreadingHTTPServer.allow_reuse_address = True

STATE = {
    "version": "v623-4pillar-additive",
    "free_mb": 512.0,
    "temp_c": 34.0,
    "load_1m": 0.0,
    "ports": {},
    "train_step": 0,
    "train_loss": 0.1420,
    "governor": "NOMINAL_TRAIN"
}

def load_plugins():
    mods = []
    for p in sorted(PLUGIN_DIR.glob("*.py")):
        try:
            spec = importlib.util.spec_from_file_location(p.stem, str(p))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mods.append(mod)
        except Exception as e:
            print(f"[PLUGIN_WARN] {p.name}: {e}")
    return mods

def read_mem_mb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return 512.0

def read_temp_c():
    for z in sorted(Path("/sys/class/thermal").glob("thermal_zone*/temp")):
        try:
            v = int(z.read_text().strip())
            v = v / 1000.0 if v > 1000 else float(v)
            if 20.0 <= v <= 95.0:
                return round(v, 1)
        except Exception:
            continue
    return 35.0

def check_port(p):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.2)
    ok = (s.connect_ex(("localhost", p)) == 0)
    s.close()
    return ok

def supervisor_loop():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.close()
    while True:
        STATE["free_mb"] = read_mem_mb()
        STATE["temp_c"] = read_temp_c()
        try:
            STATE["load_1m"] = round(os.getloadavg()[0], 2)
        except Exception:
            pass
        STATE["ports"] = {str(p): ("ONLINE" if check_port(p) else "STANDBY") for p in PORTS}
        if STATE["free_mb"] < 340.0 or STATE["temp_c"] > 46.0:
            STATE["governor"] = "BBU_THROTTLE_SAFE"
        else:
            STATE["governor"] = "NOMINAL_TRAIN"
            STATE["train_step"] += 1
            STATE["train_loss"] = round(max(0.0011, STATE["train_loss"] * 0.996), 4)
        time.sleep(2.0)

class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _build_payload(self):
        payload = dict(STATE)
        for mod in load_plugins():
            if hasattr(mod, "get_state"):
                try:
                    payload.update(mod.get_state())
                except Exception:
                    pass
        return payload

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
        if self.path == "/api/v620/stream":
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                while True:
                    self.wfile.write(("data: " + json.dumps(self._build_payload()) + "\n\n").encode())
                    self.wfile.flush()
                    time.sleep(2.0)
            except Exception:
                return
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(self._build_payload()).encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="ignore")
        for mod in load_plugins():
            if hasattr(mod, "handle_post"):
                res = mod.handle_post(self.path, raw)
                if res is not None:
                    self.send_response(200)
                    self._cors()
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps(res).encode())
                    return
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "path": self.path}).encode())

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    threading.Thread(target=supervisor_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8335), Handler).serve_forever()
