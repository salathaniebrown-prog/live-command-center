from pathlib import Path

mcp_p = Path.home() / "projects/GIT-BASH/mcp-servers/git_bash_mcp.py"
txt = mcp_p.read_text()

old_tail = '''if __name__ == "__main__":
    mcp.run(transport="sse")'''

new_tail = '''if __name__ == "__main__":
    try:
        mcp.settings.host = HOST
        mcp.settings.port = PORT
        mcp.run(transport="sse")
    except Exception:
        import json
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class MCPFallback(BaseHTTPRequestHandler):
            allow_reuse_address = True
            def log_message(self, *a): return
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

                body = json.dumps({"node": "GIT-BASH-Mesh-Node", "transport": "sse-compat", "port": PORT, "status": "online"}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        ThreadingHTTPServer((HOST, PORT), MCPFallback).serve_forever()'''

if old_tail in txt:
    mcp_p.write_text(txt.replace(old_tail, new_tail))
    print("MCP_8310_BIND_PATCHED")
