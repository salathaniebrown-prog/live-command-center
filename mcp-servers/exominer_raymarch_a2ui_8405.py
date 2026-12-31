import os, gc, json, math, time, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

TARGETS = (
    {"name": "Kepler-452b", "period_d": 384.84, "depth_ppm": 218.0, "snr": 16.4, "cloud_albedo": 0.68},
    {"name": "TRAPPIST-1e", "period_d": 6.10, "depth_ppm": 5190.0, "snr": 24.8, "cloud_albedo": 0.54},
    {"name": "Proxima-Cen-b", "period_d": 11.18, "depth_ppm": 1840.0, "snr": 19.2, "cloud_albedo": 0.41},
    {"name": "TOI-700-d", "period_d": 37.42, "depth_ppm": 890.0, "snr": 14.9, "cloud_albedo": 0.72}
)

def exominer_and_clouds():
    t = time.time()
    planets = []
    for i, p in enumerate(TARGETS):
        score = round(min(0.998, 0.88 + (p["snr"] / 250.0) + 0.01 * math.sin(t + i)), 4)
        planets.append({
            "planet": p["name"], "exominer_score": score, "disposition": "CONFIRMED_EXOPLANET",
            "period_d": p["period_d"], "depth_ppm": p["depth_ppm"],
            "ue5_cloud_density": round(p["cloud_albedo"] + 0.08 * math.cos(t * 0.5 + i), 3),
            "mie_g": 0.76
        })
    agvs = []
    for a in range(8):
        prog = round((math.sin(t * 0.7 + a * 0.8) * 0.5 + 0.5), 3)
        agvs.append({"id": f"AGV-0{a+1}", "lane": (a % 4) + 1, "progress": prog, "load_kg": 420 + (a * 35)})
    return {
        "port": 8405,
        "exominer_arch": "NASA_EXOMINER_MULTI_BRANCH_CNN",
        "raymarch_cfg": {"steps": 24, "shader": "VOLUMETRIC_MIE_BEER_LAMBERT_4K", "sun_az": round((t * 15) % 360, 1)},
        "planets": planets,
        "warehouse_agvs": agvs,
        "throughput_pph": 1480 + int(60 * math.sin(t * 0.4))
    }

def compile_a2ui_markdown(md_text):
    cards = []
    for line in md_text.splitlines()[:12]:
        ln = line.strip()
        if not ln: continue
        if ln.startswith("#"):
            cards.append({"type": "HEADER_BANNER", "title": ln.lstrip("# ").upper(), "accent": "#00f0ff"})
        elif ":" in ln:
            k, v = ln.lstrip("-* ").split(":", 1)
            cards.append({"type": "KPI_GAUGE", "label": k.strip(), "value": v.strip(), "accent": "#39ff14"})
        else:
            cards.append({"type": "STREAM_NODE", "text": ln.lstrip("-* "), "accent": "#f472b6"})
    if not cards:
        cards.append({"type": "KPI_GAUGE", "label": "A2UI_STATUS", "value": "READY", "accent": "#00f0ff"})
    return {"engine": "COPILOTKIT_A2UI_COMPILER", "widget_count": len(cards), "widgets": cards}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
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

        gc.collect(1)
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if "/a2ui" in u.path:
            md = qs.get("md", ["# ExoMiner Sector\n- Kepler-452b: 99.2% Transit\n- AGV Fleet: 8 Active"])[0]
            out = compile_a2ui_markdown(md)
        else:
            out = exominer_and_clouds()
        self.wfile.write(json.dumps(out).encode())

if __name__ == "__main__":
    HTTPServer(("localhost", 8405), Handler).serve_forever()
