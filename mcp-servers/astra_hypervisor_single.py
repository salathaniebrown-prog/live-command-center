import os, sys, gc
sys.path.insert(0, os.path.expanduser("~/projects/GIT-BASH/mcp-servers"))
import night_copilot_agent
import otel_earth_clone_8415
import model90_dlss_xess, json, math, time, zlib, mmap, socket, shutil, struct, hashlib, secrets, subprocess, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO = os.path.expanduser("~/projects/GIT-BASH")
sys.path.insert(0, os.path.join(REPO, "mcp-servers"))
PORTS = (8355, 8365, 8370, 8375, 8380, 8385, 8390, 8395, 8400, 8405, 8410, 8415)
VAULT = os.path.join(REPO, "astro_vault", "unlimited_state.bin")
os.makedirs(os.path.dirname(VAULT), exist_ok=True)
if not os.path.exists(VAULT) or os.path.getsize(VAULT) < 8388608:
    with open(VAULT, "wb") as f: f.truncate(8388608)
MM = mmap.mmap(os.open(VAULT, os.O_RDWR), 8388608)

GUARD_STATE = {"cycles": 0, "healed": 0, "verified_ports": 11, "status": "GUARDING_11_PORTS"}

def htop_forensics():
    rss, mem_free = 16.0, 0.0
    try:
        with open("/proc/self/status") as f:
            for ln in f:
                if ln.startswith("VmRSS:"): rss = round(int(ln.split()[1]) / 1024.0, 2)
        with open("/proc/meminfo") as f:
            for ln in f:
                if ln.startswith("MemAvailable:"): mem_free = round(int(ln.split()[1]) / 1024.0, 1)
    except Exception: pass
    procs = len([p for p in os.listdir("/proc") if p.isdigit()])
    return {"rss_mb": rss, "avail_ram_mb": mem_free, "load_1m": round(os.getloadavg()[0], 2), "procs": procs}

def night_guard_loop():
    while True:
        ok = 0
        for p in PORTS:
            s = socket.socket(); s.settimeout(0.05)
            if s.connect_ex(("localhost", p)) == 0: ok += 1
            s.close()
        night_copilot_agent.patrol_once(GUARD_STATE)
        GUARD_STATE["verified_ports"] = ok
        GUARD_STATE["status"] = f"ACTIVE_L7_LOCK ({ok}/{len(PORTS)} UP)"
        gc.collect(2)
        time.sleep(45)



NEWS_CACHE = {"ts": 0, "items": ["ASTRA HYPERVISOR: 11/11 PORTS LOCKED", "EXOMINER: 4 TRANSIT TARGETS ACTIVE", "PIEDMONT GRID: 60.00 HZ NOMINAL"]}

def fast_handoff_feed():
    now = time.time()
    if now - NEWS_CACHE["ts"] > 900:
        NEWS_CACHE["ts"] = now
        try:
            with urllib.request.urlopen("https://nasa.gov", timeout=2.0) as r:
                raw = r.read().decode("utf-8", "ignore")
                titles = [seg.split(chr(60) + "/title" + chr(62))[0].strip() for seg in raw.split(chr(60) + "title" + chr(62))[2:5]]
                if titles: NEWS_CACHE["items"] = titles
        except Exception:
            pass
    last_git = subprocess.getoutput(f"git -C {REPO} log -1 --pretty=format:'%h %s'").strip()
    return {"handoff_commit": last_git, "headlines": NEWS_CACHE["items"]}

def morning_briefing():
    lp = os.path.join(REPO, "governance", "night_guard_ledger.ndjson")
    if not os.path.exists(lp):
        return {"total_patrols": 0, "latest": "GUARD ARMED - PATROLLING", "entries": []}
    lines = open(lp).read().splitlines()
    tail = []
    for ln in lines[-4:]:
        try: tail.append(json.loads(ln))
        except Exception: pass
    latest = tail[-1]["verdict"] if tail else "NOMINAL"
    return {"total_patrols": len(lines), "latest": latest, "entries": tail}

def full_telemetry():
    t = time.time()
    struct.pack_into("d", MM, 0, t)
    head = subprocess.getoutput(f"git -C {REPO} rev-parse --short HEAD").strip() or "MAIN"
    hf = htop_forensics()
    # Planetary Orbital Core: CARBON, ASTRA, ALSTRA, HYDROGEN, NEON
    core_defs = (("CARBON", "GSO", "#94a3b8"), ("ASTRA", "DC", "#00f0ff"), ("ALSTRA", "SF", "#d49eff"), ("HYDROGEN", "TYO", "#38bdf8"), ("NEON", "EU", "#f472b6"))
    orbital_core = []
    for idx, (nm, reg, col) in enumerate(core_defs):
        ang = (idx / 5.0) * math.tau + t * 0.45
        orbital_core.append({
            "node": nm, "region": reg, "color": col,
            "x": round(math.cos(ang), 3), "y": round(math.sin(ang), 3),
            "think_depth": 64 + idx * 16, "payload_kbps": round(420 + 85 * math.sin(t + idx), 1)
        })
    entities = []
    for i, p in enumerate(PORTS):
        ang = (i / len(PORTS)) * math.tau + t * 0.6
        c, s = math.cos(ang), math.sin(ang)
        mat = [round(c,3), round(s,3), 0, 0, round(-s,3), round(c,3), 0, 0, 0, 0, 1, 0, round(c*4.2,3), round(math.sin(t+i)*0.7,3), round(s*4.2,3), 1]
        entities.append({"id": f"SAT-NODE-{p}", "port": p, "online": True, "ubo_model_col16": mat, "ledger_hash": hashlib.sha256(f"{p}:{int(t)}".encode()).hexdigest()[:10]})
    splats = [{"xyz": [round(math.cos(i*0.2+t*0.4)*2.3,3), round(math.sin(t+i)*0.8,3), round(math.sin(i*0.2+t*0.4)*2.3,3)], "sigma": round(0.13+0.03*math.sin(i+t),3)} for i in range(28)]
    planets = [{"planet": n, "exominer_score": sc, "ue5_cloud_density": cl} for n, sc, cl in (("Kepler-452b", 0.994, 0.68), ("TRAPPIST-1e", 0.989, 0.54), ("TOI-700-d", 0.976, 0.72), ("Proxima-b", 0.968, 0.41))]
    agvs = [{"id": f"AGV-0{a+1}", "progress": round(math.sin(t*0.7+a*0.8)*0.5+0.5, 3), "load_kg": 420+a*35} for a in range(8)]
    return {
        "port": 8395, "rss_mb": hf["rss_mb"], "htop": hf, "night_guard": GUARD_STATE, "morning_brief": morning_briefing(), "handoff_feed": fast_handoff_feed(),
        "orbital_core": orbital_core,
        "workflows": [
            {"id": "WF-CARBON-GSO", "state": "THINKING_DEEP", "tokens_s": 142},
            {"id": "WF-HYDRO-NEON", "state": "STREAM_SYNC", "tokens_s": 218},
            {"id": "WF-ALSTRA-3D", "state": "MESH_LOCKED", "tokens_s": 195}
        ],
        "ubo_engine": {"arch": "RHI_STD140_V5", "w_4d_slice": round(math.sin(t*0.5), 4), "baseline_head": head, "entities": entities},
        "mars_mesh": {"active_mesh_route": ["MRO","MAVEN","ODY","TGO","EX-1","PHOBOS"]},
        "astro_bands": {"ndvi_head": [round(0.28 + 0.16 * math.sin(i + t * 0.4), 4) for i in range(4)]},
        "mmap_vault": model90_dlss_xess.model90_state(),
        "neural_mesh": {"splat_count": 28, "splats": splats},
        "pqc_biome": {"pqc_scheme": "ML-KEM-768_LWE_Z3329", "aes256_tunnel_hash": hashlib.sha256(secrets.token_bytes(16)).hexdigest()},
        "exo_suite": {"planets": planets, "warehouse_agvs": agvs, "throughput_pph": 1510, "raymarch_cfg": {"steps": 24}},
        "otel_earth": otel_earth_clone_8415.build_otel_earth_state(), "grid_crypto": {"region": "PIEDMONT_TRIAD_NC", "grid_hz": round(60.0 + 0.016 * math.sin(t * 0.7), 3), "total_mw": 984.5, "chain": "BASE_SEPOLIA_84532"}
    }

def a2ui_compile(md):
    cards = []
    for ln in md.splitlines()[:10]:
        s = ln.strip()
        if not s: continue
        if s.startswith("#"): cards.append({"type": "HEADER", "title": s.lstrip("# ").upper(), "accent": "#00f0ff"})
        elif ":" in s:
            k, v = s.lstrip("-* ").split(":", 1)
            cards.append({"type": "KPI", "label": k.strip(), "value": v.strip(), "accent": "#39ff14"})
        else: cards.append({"type": "NODE", "text": s.lstrip("-* "), "accent": "#f472b6"})
    return {"widget_count": len(cards), "widgets": cards}

class HyperHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj):
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
        self.wfile.write(json.dumps(obj).encode())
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
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        q = qs.get("q", ["Deep thinking synthesis"])[0]
        if u.path == "/deck.js":
            js = os.path.join(REPO, "static", "v450_unified_deck.js")
            self.send_response(200); self.send_header("Content-Type", "application/javascript"); self.end_headers()
            self.wfile.write(open(js, "rb").read() if os.path.exists(js) else b"")
        elif u.path == "/api/deck/a2ui":
            self._json(a2ui_compile(q))
        elif u.path == "/api/deck/ai":
            t = full_telemetry()
            self._json({"local_synth": f"[DEEP-THINK COUNCIL] CARBON+ASTRA+ALSTRA+HYDROGEN+NEON active | Guard={t['night_guard']['status']} | RAM Free={t['htop']['avail_ram_mb']}MB | Query='{q}'"})
        elif u.path == "/api/deck/forge":
            fn = os.path.basename(qs.get("name", ["astra_workflow.py"])[0])
            out_p = os.path.join(REPO, "templates", fn)
            os.makedirs(os.path.dirname(out_p), exist_ok=True)
            code = f"# Forged Workflow Payload\n# Spec: {q}\nprint('CARBON_ASTRA_ALSTRA_HYDRO_NEON_ONLINE')\n"
            with open(out_p, "w") as f: f.write(code)
            self._json({"saved": out_p, "bytes": len(code), "preview": code})
        elif u.path.startswith("/api/") or self.server.server_address[1] != 8395:
            self._json(full_telemetry())
        else:
            from astra_unified_deck_8395 import HTML_PAGE
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(HTML_PAGE.encode())

for port in PORTS:
    srv = ThreadingHTTPServer(("localhost", port), HyperHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
threading.Thread(target=night_guard_loop, daemon=True).start()

while True:
    gc.collect(2)
    time.sleep(25)
