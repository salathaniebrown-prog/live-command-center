#!/usr/bin/env python3
"""Auto-generated build from ebook: Chapter 1 Edge OMS. Chapter 2 FIX Gateway"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

MODULES = [
  "Chapter 1 Edge OMS. Chapter 2 FIX Gateway"
]

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"app": "Chapter 1 Edge OMS. Chapter 2 FIX Gateway", "modules": MODULES, "status": "ONLINE"}, indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)

if __name__ == "__main__":
    print("Running Chapter 1 Edge OMS. Chapter 2 FIX Gateway on :8190")
    HTTPServer(("0.0.0.0", 8190), Handler).serve_forever()
