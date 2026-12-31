import json, os, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")
TIERS = [
    ("VRLA Tech 4x RTX PRO 6000", 156000.0, 118500.0, 384, 2850, "240V/30A"),
    ("Yangcom 6x RTX PRO 6000", 135000.0, 112000.0, 576, 3950, "2x 240V/20A"),
    ("Microless Extreme AI 4x", 125886.72, 104200.0, 384, 2700, "240V/20A"),
    ("MBPC 4x RTX PRO 6000", 108999.99, 99800.0, 384, 2650, "240V/20A"),
    ("GamerTech Dual RTX PRO 6000", 78226.01, 64500.0, 192, 1480, "240V/15A"),
    ("NIMO AI Workstation Pro", 45499.0, 38900.0, 96, 980, "120V/15A"),
    ("CLX Horus (TR 9980X)", 36449.99, 31200.0, 96, 920, "120V/15A"),
    ("CLX Horus (TR 9970X)", 25389.99, 22400.0, 96, 840, "120V/15A"),
]

def payload():
    models, tvram, tkwh, tcost = [], 0, 0.0, 0.0
    for name, pre, diy, vram, w, ckt in TIERS:
        kwh = round((w * 24) / 1000.0, 2)
        opex = round(kwh * 0.12, 2)
        rev = round(vram * 0.48, 2)
        tvram += vram; tkwh += kwh; tcost += opex
        models.append({"name": name, "vram_gb": vram, "diy_savings_usd": round(pre - diy, 2), "daily_kwh_24_7": kwh, "est_daily_net_pnl_usd": round(rev - opex, 2), "circuit": ckt})
    net = round((tvram * 0.48) - tcost, 2)
    return {
        "v": "v930", "port": 8403, "ts": time.strftime("%H:%M:%S"),
        "fleet_summary": {"fleet_vram_gb": tvram, "fleet_daily_kwh": round(tkwh, 2), "fleet_daily_net_pnl_usd": net, "wallet_5way_split_usd": round(net / 5.0, 2)},
        "models": models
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

        b = json.dumps(payload(), indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8403), H).serve_forever()
