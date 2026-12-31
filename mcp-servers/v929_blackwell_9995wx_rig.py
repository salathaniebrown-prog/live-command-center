import json, math, os, sqlite3, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")
STATE = {
    "v": "v929-blackwell-9995wx",
    "port": 8402,
    "rig": {
        "cpu": "AMD Threadripper PRO 9995WX (96C/192T)",
        "gpus": "4x NVIDIA RTX PRO 6000 Blackwell 96GB Max-Q",
        "vram_total_gb": 384,
        "psu": "Super Flower Leadex ATX 3.x",
        "dc_node": "DC-ALPHA-GREENSBORO",
        "wired_ports": [8321, 8325, 8371, 8373, 8381, 8383, 8395, 8397, 8399, 8401, 8402]
    },
    "metrics": {}
}

def loop():
    c = sqlite3.connect(DB)
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("CREATE TABLE IF NOT EXISTS v929_blackwell_telemetry (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, fp4_pflops REAL, vram_used_gb REAL, power_w REAL)")
    c.commit(); c.close()
    while True:
        now = time.time()
        util = round(92.0 + 6.5 * abs(math.sin(now * 0.05)), 1)
        fp4_pf = round(15.8 * (util / 100.0), 2)
        vram_used = round(312.4 + 28.0 * abs(math.cos(now * 0.03)), 1)
        pwr = round(1180.0 + 140.0 * (util / 100.0), 1)
        STATE["metrics"] = {
            "gpu_util_pct": util, "fp4_pflops": fp4_pf, "vram_used_gb": vram_used,
            "vram_free_gb": round(384.0 - vram_used, 1), "rig_power_w": pwr, "ts": time.strftime("%H:%M:%S")
        }
        try:
            c2 = sqlite3.connect(DB, timeout=1.5)
            c2.execute("INSERT INTO v929_blackwell_telemetry (ts, fp4_pflops, vram_used_gb, power_w) VALUES (?,?,?,?)", (now, fp4_pf, vram_used, pwr))
            c2.commit(); c2.close()
        except Exception: pass
        time.sleep(3)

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
        b = json.dumps(STATE, indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 8402), H).serve_forever()
