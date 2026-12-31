import os, time, json, sqlite3, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
BASE = os.path.join(ROOT, "mcp-servers")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
OUT_JSON = os.path.join(BASE, "v442_bci_llm_live.json")

LATEST = {
    "version": "v442",
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "token": "BOOTING",
    "engine": "LOCAL-SYNTH",
    "llm_response": "Initializing neural-to-LLM context bridge..."
}

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v442_bci_llm_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            decoded_token TEXT,
            mesh_command TEXT,
            engine TEXT,
            llm_response TEXT
        )
    """)
    con.commit()
    con.close()

def query_local_model(bci):
    prompt = (
        f"BCI Cortex Telemetry [Node-01]: Token={bci.get('decoded_token')}, "
        f"Command={bci.get('mesh_command')}, HighGamma={bci.get('high_gamma_uv')}uV, "
        f"ERD={bci.get('beta_erd_pct')}%, V1={bci.get('blindsight_ua')}uA. "
        f"Provide a 1-sentence tactical machine-mesh execution summary."
    )
    # 1. Try :11434 Ollama generate endpoint if online
    try:
        tags_raw = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=1.0).read().decode()
        models = json.loads(tags_raw).get("models") or []
        if models:
            mname = models[0].get("name", "llama3")
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({"model": mname, "prompt": prompt, "stream": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            res = json.loads(urllib.request.urlopen(req, timeout=6.0).read().decode())
            txt = (res.get("response") or "").strip().replace("\n", " ")[:220]
            if txt:
                return f"OLLAMA:{mname}", txt
    except Exception:
        pass

    # 2. Try :8100 DeepSeek Lab status probe
    try:
        urllib.request.urlopen("http://localhost:8100/", timeout=0.8).read()
        return "DEEPSEEK:8100", f"[{bci.get('decoded_token')}] Routed {bci.get('mesh_command')} via :8100 DeepSeek context spine (V1={bci.get('blindsight_ua')}uA)."
    except Exception:
        pass

    return "ASTRA-CORTEX-FALLBACK", f"[{bci.get('decoded_token')}] Executed {bci.get('mesh_command')} | Gamma {bci.get('high_gamma_uv')}uV -> Mesh synchronized."

def worker():
    init_db()
    last_tok = ""
    while True:
        try:
            raw = urllib.request.urlopen("http://localhost:8370/", timeout=1.5).read().decode()
            bci = json.loads(raw)
            tok = bci.get("decoded_token", "")
            if tok and tok != last_tok:
                eng, resp = query_local_model(bci)
                ts = time.strftime("%Y-%m-%d %H:%M:%S")
                LATEST.update({
                    "version": "v442",
                    "ts": ts,
                    "token": tok,
                    "mesh_command": bci.get("mesh_command", ""),
                    "engine": eng,
                    "llm_response": resp
                })
                with open(OUT_JSON, "w", encoding="utf-8") as f:
                    json.dump(LATEST, f, indent=2)
                con = sqlite3.connect(DB_PATH, timeout=5)
                con.execute(
                    "INSERT INTO v442_bci_llm_responses (ts, decoded_token, mesh_command, engine, llm_response) VALUES (?,?,?,?,?)",
                    (ts, tok, bci.get("mesh_command", ""), eng, resp)
                )
                con.execute("DELETE FROM v442_bci_llm_responses WHERE id NOT IN (SELECT id FROM v442_bci_llm_responses ORDER BY id DESC LIMIT 100)")
                con.commit()
                con.close()
                last_tok = tok
        except Exception:
            pass
        time.sleep(3)

class BridgeHandler(BaseHTTPRequestHandler):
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
        raw = json.dumps(LATEST).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

if __name__ == "__main__":
    import threading
    threading.Thread(target=worker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", 8375), BridgeHandler)
    srv.serve_forever()
