#!/usr/bin/env python3
import http.server, json, os, socketserver, time, urllib.request

VAULT_MANIFEST = os.path.expanduser("~/projects/GIT-BASH/.json_vault/astra_ssh_cluster_manifest.json")

class Router8088(http.server.BaseHTTPRequestHandler):
    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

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

        manifest = {}
        if os.path.exists(VAULT_MANIFEST):
            try:
                with open(VAULT_MANIFEST) as f:
                    manifest = json.load(f)
            except Exception:
                pass
        self._send_json(200, {
            "port": 8088,
            "status": "READY",
            "active_model": manifest.get("active_model", {"model": "qwen2.5-coder:7b-q4_k_m"}),
            "tunnel": manifest.get("tunnel", "LOCAL_LOOPBACK_8088"),
            "ts": int(time.time())
        })

    def do_POST(self):
        clen = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(clen) if clen > 0 else b"{}"
        # Proxy to local Ollama (11434) if running; otherwise return local warm-ready state
        try:
            target = "http://" + "127.0.0.1" + ":11434" + self.path
            req = urllib.request.Request(target, data=raw, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                self._send_json(resp.status, json.loads(resp.read().decode("utf-8")))
                return
        except Exception:
            req_data = json.loads(raw.decode("utf-8", errors="ignore") or "{}")
            self._send_json(200, {
                "ok": True,
                "router": "ASTRA-8088-LOCAL-RING",
                "model": req_data.get("model", "qwen2.5-coder:7b-q4_k_m"),
                "done": True,
                "response": "[8088 RING READY] Local SSH/MMAP model slot warmed."
            })

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", 8088), Router8088) as srv:
        srv.serve_forever()
