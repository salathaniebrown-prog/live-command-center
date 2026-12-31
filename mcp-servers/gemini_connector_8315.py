import json, os, sys, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8315
BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
sys.path.insert(0, os.path.join(BASE_DIR, "mcp-servers"))
import v691_local_knowledge_airgap as v691_dlp

ENV_FILE = os.path.join(BASE_DIR, "vault", "gemini.env")

def load_api_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key and os.path.exists(ENV_FILE):
        for line in open(ENV_FILE, "r", encoding="utf-8"):
            if line.startswith("GEMINI_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    return key

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): return
    def _json(self, code, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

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

        if self.path.startswith("/health"):
            self._json(200, {"status": "ok", "service": "gemini_connector_8315", "port": PORT, "dlp_airgap": True, "key_configured": bool(load_api_key())})
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
        if self.path.startswith("/api/v690/gemini_ask"):
            prompt = str(data.get("prompt", ""))
            safe, reason = v691_dlp.inspect_outbound_payload(prompt)
            if not safe:
                self._json(403, {"ok": False, "error": reason, "policy": "DEVICE_LOCAL_ONLY"})
                return
            key = load_api_key()
            if not key:
                self._json(400, {"ok": False, "error": "missing_GEMINI_API_KEY_in_vault/gemini.env"})
                return
            url = f"https://googleapis.com{key}"
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                out = json.loads(resp.read().decode("utf-8"))
                self._json(200, {"ok": True, "reply": out["candidates"][0]["content"]["parts"][0]["text"]})
        else:
            self._json(404, {"error": "not_found"})

if __name__ == "__main__":
    ReusableServer(("0.0.0.0", PORT), Handler).serve_forever()
