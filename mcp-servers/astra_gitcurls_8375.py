import os, gc, json, math, time, socket, hashlib, sqlite3, subprocess, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

REPO = os.path.expanduser("~/projects/GIT-BASH")
DB = os.path.join(REPO, "astra_v343_worlds.db")
PORTS = (8310, 8321, 8325, 8330, 8335, 8340, 8350, 8355, 8360, 8365, 8370, 8375, 8380, 8385)

def col_major_mat4(tx, ty, tz, ang, w_phase):
    c, s = math.cos(ang), math.sin(ang)
    scale = 1.0 + 0.15 * math.sin(w_phase)
    return [
        round(c * scale, 4), round(s * scale, 4), 0.0, 0.0,
        round(-s * scale, 4), round(c * scale, 4), 0.0, 0.0,
        0.0, 0.0, round(scale, 4), 0.0,
        round(tx, 4), round(ty, 4), round(tz, 4), 1.0
    ]

def quick_get(url):
    try:
        with urllib.request.urlopen(url, timeout=0.35) as r:
            return json.loads(r.read().decode())
    except Exception:
        return {}

def audit_baseline():
    live = {}
    for p in PORTS:
        s = socket.socket()
        s.settimeout(0.04)
        live[str(p)] = 200 if s.connect_ex(("localhost", p)) == 0 else 0
        s.close()
    head = subprocess.getoutput(f"git -C {REPO} rev-parse --short HEAD").strip() or "LOCAL"
    with sqlite3.connect(DB, timeout=5.0) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS gitcurls_baseline (ts REAL, head TEXT, ports_json TEXT)")
        conn.execute("INSERT INTO gitcurls_baseline VALUES (?, ?, ?)", (time.time(), head, json.dumps(live)))
    return {"port": 8375, "baseline_head": head, "ports": live}

def engine_frame():
    t = time.time()
    base = audit_baseline()
    mars = quick_get("http://localhost:8380/api/mars/mesh")
    astro = quick_get("http://localhost:8385/api/astro/bands")
    ndvi = astro.get("ndvi_head", [0.25, 0.18, 0.10, 0.02])
    entities, cmd_queue = [], []
    for i, (p_str, st) in enumerate(base["ports"].items()):
        ang = (i / len(PORTS)) * math.tau + (t * 0.6)
        r = 4.2 if st == 200 else 6.8
        z_mod = ndvi[i % len(ndvi)] * 2.0
        m_mat = col_major_mat4(math.cos(ang) * r, math.sin(t + i) * 0.8 + z_mod, math.sin(ang) * r, ang, t + i)
        sha = hashlib.sha256(f"{p_str}:{st}:{int(t)}".encode()).hexdigest()[:16]
        entities.append({"id": f"SAT-NODE-{p_str}", "online": st == 200, "ubo_model_col16": m_mat, "ledger_hash": sha})
        op = "DRAW_ASTRO_NDVI" if p_str == "8385" else ("DRAW_MARS_RELAY" if p_str == "8380" else ("DRAW_BSP_SECTOR" if st == 200 else "DRAW_TRACE_UFO"))
        cmd_queue.append({"op": op, "target": p_str, "ubo_offset": i * 64})
    gc.collect(1)
    return {
        "arch": "DECOUPLED_RHI_QUEUE_V3",
        "ubo_layout": "std140_col_major_16B_stride",
        "w_4d_slice": round(math.sin(t * 0.5), 4),
        "mars_hops": len(mars.get("active_mesh_route", [])),
        "astro_ndvi_head": ndvi[:4],
        "baseline_head": base["baseline_head"],
        "cmd_queue": cmd_queue,
        "entities": entities
    }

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

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        out = engine_frame() if "/engine" in self.path else audit_baseline()
        self.wfile.write(json.dumps(out).encode())

if __name__ == "__main__":
    HTTPServer(("localhost", 8375), Handler).serve_forever()
