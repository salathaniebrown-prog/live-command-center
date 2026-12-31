import json, math, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def merge_no_overwrite(base, addon):
    out = dict(base)
    for k, v in addon.items():
        if k not in out:
            out[k] = v
        elif isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = merge_no_overwrite(out[k], v)
    return out

def get_merged():
    now = time.time()
    try:
        base = json.loads(urllib.request.urlopen("http://localhost:8396/api", timeout=0.6).read().decode())
    except Exception:
        base = {"v": "v924-base"}

    boost_ratio = round(0.38 + 0.08 * abs(math.sin(now * 0.04)), 2)
    addon = {
        "merge_mode": "NO_OVERWRITE_AUTO",
        "merged_port": 8397,
        "tsmc_a14_n2": {
            "n2_baseline": {"transistor": "1st-Gen Nanosheet", "freq_ghz": 4.2, "power_w": 280.0},
            "a14_nanoflex_pro": {
                "transistor": "2nd-Gen Nanosheet (Boost + Low-Power Cells)",
                "speed_gain_vs_n2_pct": 14.5,
                "power_cut_vs_n2_pct": 27.5,
                "logic_density_gain_pct": 22.0,
                "boost_cell_mix": boost_ratio,
                "effective_ghz": round(4.2 * (1.0 + 0.145 * boost_ratio), 3),
                "effective_power_w": round(280.0 * (1.0 - 0.275 * (1.0 - boost_ratio)), 1),
            },
        },
    }
    return merge_no_overwrite(base, addon)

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

        b = json.dumps(get_merged(), indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8397), H).serve_forever()
