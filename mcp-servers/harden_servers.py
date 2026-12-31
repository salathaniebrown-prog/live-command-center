from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Wrap do_GET and do_POST in mesh_3d.py with clean JSON error responses so RemoteDisconnected never happens
m3d = base / "mesh_3d.py"
txt = m3d.read_text()
if "def _safe_post" not in txt:
    txt = txt.replace(
        "    def do_POST(self):\n",
        "    def do_POST(self):\n        try:\n            self._safe_post()\n        except Exception as exc:\n            self.send_raw(json.dumps({\"ok\": False, \"err\": str(exc)}).encode(), \"application/json\", 500)\n    def _safe_post(self):\n",
    )
    m3d.write_text(txt)

# 2. Harden git_bash_mcp.py main entrypoint so 8310 always stays up
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
idx = gtxt.find('if __name__ == "__main__":')
if idx != -1:
    clean_main = '''if __name__ == "__main__":
    import json
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    class MCPNodeHTTP(BaseHTTPRequestHandler):
        allow_reuse_address = True
        def log_message(self, *a): return
        def _send(self, obj, ct="application/json"):
            b = json.dumps(obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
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

            if self.path == "/sse":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(b"event: endpoint\\ndata: /messages\\n\\n")
                self.wfile.flush()
                return
            self._send({"node": "GIT-BASH-Mesh-Node", "status": "online", "port": PORT})
        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            tool = req.get("tool", "")
            args = req.get("args", {})
            fn = globals().get(tool)
            if callable(fn):
                self._send({"ok": True, "tool": tool, "result": fn(**args)})
            else:
                self._send({"ok": False, "err": f"UNKNOWN_TOOL:{tool}"})
    ThreadingHTTPServer((HOST, PORT), MCPNodeHTTP).serve_forever()
'''
    mcp_p.write_text(gtxt[:idx] + clean_main)

print("SERVERS_HARDENED_8310_8320")
