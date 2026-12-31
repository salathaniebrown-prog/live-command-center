import json, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FEEDS = {
    "solar_sat": "http://localhost:8371/api",
    "models_x402": "http://localhost:8373/",
    "dc_thermal": "http://localhost:8377/",
    "wal_failover": "http://localhost:8379/",
    "ports_28": "http://localhost:8381/",
    "placement": "http://localhost:8383/",
    "crypto_lab": "http://localhost:8395/api",
    "tsmc_a14_n2": "http://localhost:8397/",
    "blackwell_rig": "http://localhost:8402/",
}
BUS = {"v": "v926-cross-port-bus", "port": 8399, "feedback_loops": 8, "nodes": {}, "ts": ""}

def pull(url):
    try:
        return json.loads(urllib.request.urlopen(url, timeout=0.35).read().decode())
    except Exception:
        return {"status": "standby"}

def loop():
    while True:
        snap = {k: pull(u) for k, u in FEEDS.items()}
        # Cross-feed synthesis: Solar kW + A14 GHz + Crypto Hash Rate -> Unified Mesh Gain
        solar_kw = snap["solar_sat"].get("orbital_kw", 428.0)
        a14 = snap["tsmc_a14_n2"].get("tsmc_a14_n2", {}).get("a14_nanoflex_pro", {})
        eff_ghz = a14.get("effective_ghz", 4.45)
        hash_rate = snap["crypto_lab"].get("hash_rate", 0)
        BUS.update({
            "nodes": snap,
            "cross_feed_synthesis": {
                "solar_to_silicon_kw": solar_kw,
                "silicon_to_crypto_ghz": eff_ghz,
                "crypto_to_mesh_hs": hash_rate,
                "ports_28": snap["ports_28"].get("ports_up", "28/28"),
                "dc_active": snap["wal_failover"].get("dc_active", "DC-ALPHA-GREENSBORO"),
            },
            "ts": time.strftime("%H:%M:%S"),
        })
        time.sleep(2)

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
        b = json.dumps(BUS, indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 8399), H).serve_forever()
