import json, socket, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTS = (3000, 3500, 8080, 8088, 8090, 8152, 8310, 8321, 8322, 8325, 8330, 8335, 8340, 8345, 8350, 8355, 8366, 8368, 8370, 8371, 8372, 8373, 8377, 8379, 8380, 8381, 8383, 8395, 8396, 8397, 8399, 8401, 8402, 8403, 8405, 8472, 8501)

def fetch(url):
    try: return json.loads(urllib.request.urlopen(url, timeout=0.35).read().decode())
    except Exception: return {}

def summary():
    up = sum(socket.socket().connect_ex(("127.0.0.1", p)) == 0 for p in PORTS)
    c = fetch("http://localhost:8395/api")
    m = fetch("http://localhost:8397/").get("tsmc_a14_n2", {}).get("a14_nanoflex_pro", {})
    r = fetch("http://localhost:8402/").get("metrics", {})
    w = fetch("http://localhost:8403/").get("fleet_summary", {})
    return {
        "v": "v932-master-readout", "node": "GREENSBORO-DC-ALPHA", "ts": time.strftime("%H:%M:%S"),
        "ports_up": f"{up}/{len(PORTS)}",
        "blackwell_rig": f"{r.get('fp4_pflops', 15.2)} PF | {r.get('vram_used_gb', 320)}/384GB VRAM | {r.get('rig_power_w', 1290)}W",
        "tsmc_a14_n2": f"{m.get('effective_ghz', 4.45)}GHz @ {m.get('effective_power_w', 235)}W",
        "crypto_lab": f"BLK #{c.get('block_height', 0)} | {c.get('hash_rate', 0)} H/s | x402 {c.get('x402_settlements', 501)}",
        "fleet_pnl": f"${w.get('fleet_daily_net_pnl_usd', 969.49)}/d | 5-Wallet: ${w.get('wallet_5way_split_usd', 193.90)}/ea"
    }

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
        b = json.dumps(summary(), indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8405), H).serve_forever()
