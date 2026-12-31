import hashlib, json, os, sqlite3, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_MAIN = os.path.join(ROOT, "astra_datalab.db")
DB_CRYPTO = os.path.join(ROOT, "crypto_platform.db")
STATE = {"v": "v923-crypto-lab", "port": 8395, "merkle_root": "INIT", "block_height": 0, "x402_settlements": 0, "hash_rate": 0, "chain": "BASE-SEPOLIA-84532"}

def mine_and_sync():
    c = sqlite3.connect(DB_CRYPTO)
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("CREATE TABLE IF NOT EXISTS v923_merkle_blocks (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, merkle_root TEXT, hash_rate INTEGER, settlements INTEGER)")
    c.commit(); c.close()
    while True:
        t0 = time.perf_counter()
        h = hashlib.sha256(f"ASTRA-ALSTRA-CRYPTO-{time.time()}".encode()).digest()
        for _ in range(15000): h = hashlib.sha256(h).digest()
        rate = int(15000 / max(time.perf_counter() - t0, 1e-4))
        merkle = h.hex()[:24]
        s_cnt, t_cnt = 0, 0
        try:
            c1 = sqlite3.connect(DB_MAIN, timeout=1.5)
            s_cnt = c1.execute("SELECT COUNT(*) FROM x402_settlements").fetchone()[0]
            c1.close()
        except Exception: pass
        try:
            c2 = sqlite3.connect(DB_CRYPTO, timeout=1.5)
            c2.execute("INSERT INTO v923_merkle_blocks (ts, merkle_root, hash_rate, settlements) VALUES (?,?,?,?)", (time.time(), merkle, rate, s_cnt))
            c2.commit()
            t_cnt = c2.execute("SELECT COUNT(*) FROM v923_merkle_blocks").fetchone()[0]
            c2.close()
        except Exception: pass
        STATE.update({"merkle_root": merkle, "block_height": t_cnt, "x402_settlements": s_cnt, "hash_rate": rate, "ts": time.strftime("%H:%M:%S")})
        time.sleep(5)

HTML = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>CRYPTO LAB :8395</title><style>body{{background:#030712;color:#00f0ff;font-family:monospace;padding:16px}}pre{{color:#39ff14;font-size:14px}}</style></head><body><h3>ASTRA // ALSTRA // GIT-BASH CRYPTO LAB (:8385)</h3><pre id="out"></pre>{chr(60)}script>async function u(){{const r=await fetch('/api');document.getElementById('out').innerText=JSON.stringify(await r.json(),null,2)}}u();setInterval(u,3000);{chr(60)}/script></body></html>"""

class H(BaseHTTPRequestHandler):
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
        is_api = self.path.startswith("/api")
        b = json.dumps(STATE, indent=2).encode() if is_api else HTML.encode()
        self.send_response(200); self.send_header("Content-Type", "application/json" if is_api else "text/html"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=mine_and_sync, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 8395), H).serve_forever()
