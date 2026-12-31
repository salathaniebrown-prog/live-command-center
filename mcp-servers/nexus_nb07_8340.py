#!/usr/bin/env python3
import os, json, time, signal, socket, sqlite3, hashlib, subprocess, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8340
DB_PATH = "astra_v343_worlds.db"
HTML_PATH = Path("mcp-servers/nexus_nb07_8340.html")

PORTS = [
    ("NB07-NEXUS", 8340, "mcp-servers/nexus_nb07_8340.py"),
    ("SAB-LAB-8335", 8335, "mcp-servers/astra_lab_8335.py"),
    ("UE6-NDFC-8330", 8330, "mcp-servers/ue6_datacenter_8330.py"),
    ("HYPERMESH-8325", 8325, "mcp-servers/hypermesh_8325.py"),
    ("MESH-3D-8321", 8321, "mcp-servers/mesh_3d.py"),
    ("GIT-MCP-8310", 8310, "git_bash_mcp.py"),
    ("NEURO-GW-8088", 8088, "mcp-servers/neuro_gateway.py"),
    ("DSEEK-8100", 8100, "mcp-servers/dseek_bridge.py"),
]

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True

def probe(item):
    name, port, script = item
    t0 = time.perf_counter()
    s = socket.socket()
    s.settimeout(0.15)
    ok = (s.connect_ex(("localhost", port)) == 0)
    s.close()
    ms = round((time.perf_counter() - t0) * 1000, 1) if ok else 0.0
    return {"name": name, "port": port, "script": script, "online": ok, "ms": ms}

def exec_port_op(target_port, mode):
    tmp_dir = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"
    os.makedirs(tmp_dir, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": "mcp-servers"}
    acted = []
    for name, port, script in PORTS:
        if port == PORT or (target_port != 0 and port != target_port):
            continue
        if mode == "STOP" and script:
            base = os.path.basename(script)
            regex = "[" + base[0] + "]" + base[1:]
            try:
                for p in subprocess.check_output(["pgrep", "-f", regex], text=True).strip().splitlines():
                    os.kill(int(p), signal.SIGTERM)
                acted.append(f"STOP:{port}")
            except Exception:
                pass
        elif mode in ("PUSH", "HEAL") and script and os.path.exists(script):
            if not probe((name, port, script))["online"]:
                lf = open(f"{tmp_dir}/astra_{port}.log", "ab")
                subprocess.Popen(["python3", script], env=env, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
                acted.append(f"START:{port}")
            else:
                acted.append(f"SYNC:{port}")
    if acted:
        time.sleep(0.4)
    return acted

def get_state(cmd="STREAM", target_port=0, mode="PUSH"):
    acted = exec_port_op(target_port, mode) if cmd in ("PORT_OP", "GLYPH_3", "GLYPH_7") else []
    with ThreadPoolExecutor(max_workers=8) as ex:
        plist = list(ex.map(probe, PORTS))

    up_cnt = sum(1 for p in plist if p["online"])
    deployed = 6366 + (up_cnt * 79)
    now_t = time.time()

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    if cmd in ("GLYPH_5", "WAL_SYNC"):
        con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    con.execute("CREATE TABLE IF NOT EXISTS nexus_nb07_8340 (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, cmd TEXT, deployed INTEGER, up_cnt INTEGER);")
    cur = con.execute("INSERT INTO nexus_nb07_8340 (ts, cmd, deployed, up_cnt) VALUES (?, ?, ?, ?);", (now_t, cmd, deployed, up_cnt))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    proof = hashlib.sha256(f"NB07|{wal_id}|{deployed}|{up_cnt}|{now_t}".encode()).hexdigest()[:24].upper()
    return {
        "ok": True,
        "wal_id": wal_id,
        "cmd": cmd,
        "acted": acted,
        "online": up_cnt,
        "total": len(plist),
        "deployed": deployed,
        "ports": plist,
        "proof": "0x" + proof,
    }

class NB07Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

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
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/nb07/state":
            qs = urllib.parse.parse_qs(parsed.query)
            cmd = (qs.get("cmd", ["STREAM"])[0]).upper().strip()
            tport = int(qs.get("port", ["0"])[0] or 0)
            mode = (qs.get("mode", ["PUSH"])[0]).upper().strip()
            body = json.dumps(get_state(cmd, tport, mode)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path in ("/", "/index.html"):
            html = HTML_PATH.read_bytes() if HTML_PATH.exists() else b"<h1>NEXUS NB-07 :8340</h1>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)
            return

        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    srv = ReusableServer(("0.0.0.0", PORT), NB07Handler)
    print(f"NEXUS BROWN NB-07 live on http://localhost:{PORT}")
    srv.serve_forever()
