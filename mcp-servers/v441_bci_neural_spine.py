import os, math, time, json, sqlite3, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
BASE = os.path.join(ROOT, "mcp-servers")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
OUT_JSON = os.path.join(BASE, "v441_bci_live.json")

INTENT_VOCAB = (
    ("STENTRODE_CLICK_01", "EXEC_WORKFLOW:wf_02_wal_atomic_backup", "Motor cortex beta-ERD burst -> Atomic WAL backup"),
    ("ECOG_GAZE_LOCK_02", "FOCUS_5D_ARTIFACT:ART-SUB-01", "Occipital V1 phosphene lock -> Kepler-452b Hypercore"),
    ("STENTRODE_SWEEP_03", "SYNC_MESH_BUS:ALL_PORTS", "Precentral gyrus gamma-sync -> Cross-port directive"),
    ("ECOG_SPEECH_SYN_04", "LLM_CONTEXT_INJECT:8100", "Broca/STG phoneme decode -> DeepSeek/Ollama context"),
)

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v441_bci_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            modality TEXT,
            gamma_uv REAL,
            beta_erd_pct REAL,
            phosphene_ua REAL,
            decoded_token TEXT,
            mesh_command TEXT,
            synthesized_speech TEXT
        )
    """)
    con.commit()
    con.close()

def synthesize_frame():
    now = time.time()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    idx = int((now // 6) % len(INTENT_VOCAB))
    token, cmd, speech = INTENT_VOCAB[idx]

    # Simulated 64-ch ECoG high-gamma (70-150Hz) & Stentrode beta-ERD telemetry
    gamma_uv = round(42.5 + 18.4 * abs(math.sin(now * 0.7)), 2)
    beta_erd = round(64.0 + 24.5 * math.cos(now * 0.5), 1)
    # Blindsight V1 microstimulation pulse amplitude (uA) & 16x16 phosphene density
    phosphene_ua = round(28.0 + 14.0 * abs(math.sin(now * 0.9)), 2)
    grid_16 = [round(abs(math.sin(now + i * 0.4)), 2) for i in range(16)]

    return {
        "version": "v441",
        "ts": ts,
        "node": "GREENSBORO-NODE-01",
        "ecog_channels": 64,
        "stentrode_leads": 16,
        "high_gamma_uv": gamma_uv,
        "beta_erd_pct": beta_erd,
        "blindsight_ua": phosphene_ua,
        "phosphene_row": grid_16,
        "decoded_token": token,
        "mesh_command": cmd,
        "synthesized_speech": speech
    }

def dispatch_mesh_action(frame):
    cmd = frame["mesh_command"]
    try:
        if cmd.startswith("EXEC_WORKFLOW:"):
            wf_id = cmd.split(":", 1)[1]
            urllib.request.urlopen(f"http://localhost:8355/api/v13/run_template?id={wf_id}", timeout=2).read()
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute(
            "INSERT INTO v441_bci_telemetry (ts, modality, gamma_uv, beta_erd_pct, phosphene_ua, decoded_token, mesh_command, synthesized_speech) VALUES (?,?,?,?,?,?,?,?)",
            (frame["ts"], "ECOG64+STENTRODE16+V1", frame["high_gamma_uv"], frame["beta_erd_pct"], frame["blindsight_ua"], frame["decoded_token"], cmd, frame["synthesized_speech"])
        )
        con.execute("DELETE FROM v441_bci_telemetry WHERE id NOT IN (SELECT id FROM v441_bci_telemetry ORDER BY id DESC LIMIT 120)")
        con.commit()
        con.close()
    except Exception:
        pass

class BCIHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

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
        frame = synthesize_frame()
        raw = json.dumps(frame).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

def loop_worker():
    init_db()
    last_token = ""
    while True:
        frame = synthesize_frame()
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(frame, f, indent=2)
        if frame["decoded_token"] != last_token:
            dispatch_mesh_action(frame)
            last_token = frame["decoded_token"]
        time.sleep(3)

if __name__ == "__main__":
    import threading
    threading.Thread(target=loop_worker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8370), BCIHandler)
    srv.serve_forever()
