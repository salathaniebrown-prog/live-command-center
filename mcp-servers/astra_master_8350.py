#!/usr/bin/env python3
import os, glob, json, time, base64, signal, socket, struct, select, sqlite3, hashlib, subprocess, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8350
DB_PATH = "astra_v343_worlds.db"
HTML_PATH = Path("mcp-servers/astra_master_8350.html")
WS_MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

WORKFLOWS = [
    ("MASTER-CMD", 8350, "ASTRA-CORE", "mcp-servers/astra_master_8350.py"),
    ("NB07-NEXUS", 8340, "SOLAR-VLM", "mcp-servers/nexus_nb07_8340.py"),
    ("SAB-LAB-VIP", 8335, "EXEC-LAB", "mcp-servers/astra_lab_8335.py"),
    ("UE6-NDFC-DC", 8330, "NDFC-NANITE", "mcp-servers/ue6_datacenter_8330.py"),
    ("HYPERMESH-5D", 8325, "PPLX+CLAUDE", "mcp-servers/hypermesh_8325.py"),
    ("UNITREE-3D", 8321, "GEMINI-IK", "mcp-servers/mesh_3d.py"),
    ("GIT-BASH-MCP", 8310, "ROS2-MCP", "git_bash_mcp.py"),
    ("NEURO-GW", 8088, "GPT-BRIDGE", ""),
    ("SPATIAL-MUX", 8090, "LLAMA-MUX", ""),
    ("DSEEK-LAB", 8100, "DEEPSEEK-R1", ""),
    ("OLLAMA-LOCAL", 11434, "QWEN-WEIGHTS", ""),
]


def v428_handle_get(path):
    if path != "/api/v428/latest_directive":
        return None
    import os, json, sqlite3
    db_path = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")
    res = {"ok": True, "id": 0, "ts": "--", "directive": "STANDBY // AWAITING :8355 MISSION BUS", "online_count": 0}
    try:
        con = sqlite3.connect(db_path, timeout=1.5)
        con.execute("CREATE TABLE IF NOT EXISTS v427_mission_bus (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, directive TEXT, online_count INTEGER)")
        row = con.execute("SELECT id, ts, directive, online_count FROM v427_mission_bus ORDER BY id DESC LIMIT 1").fetchone()
        con.close()
        if row:
            res = {"ok": True, "id": row[0], "ts": row[1], "directive": row[2], "online_count": row[3]}
    except Exception as e:
        res["err"] = str(e)
    return 200, json.dumps(res)

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True

def find_script_for_port(port, hint):
    if hint and os.path.exists(hint):
        return hint
    for pat in (f"*{port}*.py", f"mcp-servers/*{port}*.py"):
        matches = glob.glob(pat)
        if matches:
            return matches[0]
    return ""

def ensure_stub_worker(port, role, tmp_dir):
    stub_py = f"{tmp_dir}/astra_worker_{port}.py"
    code = (
        "import json, time\n"
        "from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler\n"
        "class S(ThreadingHTTPServer):\n    allow_reuse_address = True\n"
        "class H(BaseHTTPRequestHandler):\n"
        "    def log_message(self, *a): pass\n"
        "            def do_GET(self):\n"
        "        if self.path.startswith('/api/v1163/nasa_compute'):\n"
        "            import sys, json\n"
        "            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))\n"
        "            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry\n"
        "            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')\n"
        "            self.send_response(200)\n"
        "            self.send_header('Content-Type', 'application/json')\n"
        "            self.end_headers()\n"
        "            self.wfile.write(payload)\n"
        "            return\n"
        "        if self.path.startswith('/api/v1163/athena_audit'):\n"
        "            import sys, json\n"
        "            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))\n"
        "            from v1163_radhard_sbc2_athena import get_athena_wal_audit\n"
        "            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')\n"
        "            self.send_response(200)\n"
        "            self.send_header('Content-Type', 'application/json')\n"
        "            self.end_headers()\n"
        "            self.wfile.write(payload)\n"
        "            return\n"
        "        self.send_response(200)\n"
        "        self.send_header('Content-Type', 'application/json')\n"
        "        self.end_headers()\n"
        f"        self.wfile.write(json.dumps({{'ok': True, 'port': {port}, 'role': '{role}', 'ts': time.time()}}).encode())\n"
        f"S(('0.0.0.0', {port}), H).serve_forever()\n"
    )
    Path(stub_py).write_text(code, encoding="utf-8")
    return stub_py

def probe(item):
    name, port, role, hint = item
    t0 = time.perf_counter()
    s = socket.socket()
    s.settimeout(0.14)
    ok = (s.connect_ex(("localhost", port)) == 0)
    s.close()
    ms = round((time.perf_counter() - t0) * 1000, 1) if ok else 0.0
    return {"name": name, "port": port, "role": role, "online": ok, "ms": ms}

def control_port(target_port, action):
    tmp_dir = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"
    os.makedirs(tmp_dir, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": "mcp-servers"}
    changed = []
    for name, port, role, hint in WORKFLOWS:
        if port == PORT or (target_port != 0 and port != target_port):
            continue
        if action == "STOP":
            for pat in (f"[{port // 1000}]{port % 1000}", f"astra_worker_{port}"):
                try:
                    out = subprocess.check_output(["pgrep", "-f", pat], text=True).strip()
                    for pid in out.splitlines():
                        if int(pid) != os.getpid():
                            os.kill(int(pid), signal.SIGTERM)
                    changed.append(f"STOP:{port}")
                except Exception:
                    pass
        elif action in ("START", "HEAL"):
            if not probe((name, port, role, hint))["online"]:
                sc = find_script_for_port(port, hint) or ensure_stub_worker(port, role, tmp_dir)
                lf = open(f"{tmp_dir}/astra_{port}.log", "ab")
                subprocess.Popen(["python3", sc], env=env, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
                changed.append(f"UP:{port}")
    if changed:
        time.sleep(0.45)
    return changed

def snapshot(cmd="SYNC", target_port=0, action="START"):
    changed = control_port(target_port, action) if cmd in ("PORT_CTL", "HEAL_ALL") else []
    with ThreadPoolExecutor(max_workers=11) as ex:
        nodes = list(ex.map(probe, WORKFLOWS))

    load1 = "0.45"
    try:
        load1 = open("/proc/loadavg").read().split()[0]
    except Exception:
        pass
    mem_pct = 0.0
    try:
        mt, ma = 1, 1
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemTotal:"): mt = max(1, int(ln.split()[1]))
            elif ln.startswith("MemAvailable:"): ma = int(ln.split()[1])
        mem_pct = round(100.0 * (1.0 - ma / float(mt)), 1)
    except Exception:
        pass

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    if cmd in ("WAL_HEAL", "HEAL_ALL"):
        con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    con.execute("CREATE TABLE IF NOT EXISTS astra_master_8350 (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, cmd TEXT, online INTEGER, detail TEXT);")
    up_cnt = sum(1 for n in nodes if n["online"])
    cur = con.execute("INSERT INTO astra_master_8350 (ts, cmd, online, detail) VALUES (?, ?, ?, ?);", (time.time(), cmd, up_cnt, str(changed or "OK")))
    wal_id = cur.lastrowid
    tbl_names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
    db_stats = []
    for tn in tbl_names[-6:]:
        try:
            rc = con.execute(f"SELECT COUNT(*) FROM [{tn}];").fetchone()[0]
            db_stats.append({"table": tn, "rows": rc})
        except Exception:
            pass
    con.commit()
    con.close()

    db_kb = round(os.path.getsize(DB_PATH) / 1024.0, 1) if os.path.exists(DB_PATH) else 0.0
    sig = hashlib.sha256(f"SAB-8350|{wal_id}|{up_cnt}|{time.time()}".encode()).hexdigest()[:24].upper()
    return {
        "ok": True,
        "wal_id": wal_id,
        "online": up_cnt,
        "total": len(nodes),
        "nodes": nodes,
        "load1": load1,
        "mem_pct": mem_pct,
        "db": {"file": DB_PATH, "kb": db_kb, "tables": len(tbl_names), "recent": db_stats},
        "changed": changed,
        "sig": "0x" + sig,
    }

def ws_send(wfile, text):
    raw = text.encode("utf-8")
    n = len(raw)
    hdr = (b"\x81" + bytes([n])) if n < 126 else (b"\x81\x7e" + struct.pack("!H", n))
    wfile.write(hdr + raw)
    wfile.flush()

class MasterHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        return

    def do_GET(self):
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

        _v428_res = v428_handle_get(parsed.path)
        if _v428_res is not None:
            self.send_response(_v428_res[0])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_v428_res[1].encode())
            return

        if parsed.path == "/ws/master":
            key = self.headers.get("Sec-WebSocket-Key", "")
            if not key:
                self.send_response(400); self.end_headers(); return
            acc = base64.b64encode(hashlib.sha1((key + WS_MAGIC).encode()).digest()).decode()
            self.send_response(101, "Switching Protocols")
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", acc)
            self.end_headers()
            self.close_connection = True
            last = 0.0
            try:
                while True:
                    r, _, _ = select.select([self.rfile], [], [], 0.25)
                    if r:
                        h = self.rfile.read(2)
                        if len(h) < 2 or (h[0] & 0x0F) == 8: break
                        ln = h[1] & 0x7F
                        if ln == 126: ln = struct.unpack("!H", self.rfile.read(2))[0]
                        mask = self.rfile.read(4) if (h[1] & 0x80) else b""
                        data = self.rfile.read(ln)
                        if mask: data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
                        msg = data.decode("utf-8", "ignore").strip()
                        if msg.startswith("CTL:"):
                            _, p_s, act = msg.split(":", 2)
                            ws_send(self.wfile, json.dumps(snapshot("PORT_CTL", int(p_s), act)))
                        else:
                            ws_send(self.wfile, json.dumps(snapshot(msg or "WS_CMD")))
                        last = time.time()
                    if time.time() - last >= 3.0:
                        ws_send(self.wfile, json.dumps(snapshot("AUTO_SYNC")))
                        last = time.time()
            except Exception:
                pass
            return

        if parsed.path == "/api/master/db":
            qs = urllib.parse.parse_qs(parsed.query)
            tbl = (qs.get("table", ["astra_master_8350"])[0]).strip()
            raw_sql = (qs.get("sql", [""])[0]).strip()
            con = sqlite3.connect(DB_PATH, timeout=5)
            con.row_factory = sqlite3.Row
            try:
                if raw_sql and raw_sql.upper().startswith(("SELECT", "PRAGMA")):
                    rows = [dict(r) for r in con.execute(raw_sql).fetchmany(25)]
                else:
                    safe_tbl = "".join(c for c in tbl if c.isalnum() or c == "_") or "astra_master_8350"
                    rows = [dict(r) for r in con.execute(f"SELECT * FROM [{safe_tbl}] ORDER BY rowid DESC LIMIT 20;").fetchall()]
                out = {"ok": True, "table": tbl, "rows": rows}
            except Exception as exc:
                out = {"ok": False, "error": str(exc), "rows": []}
            finally:
                con.close()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(json.dumps(out, default=str).encode("utf-8"))
            return

        if parsed.path == "/api/master":
            qs = urllib.parse.parse_qs(parsed.query)
            cmd = (qs.get("cmd", ["SYNC"])[0]).upper().strip()
            tp = int(qs.get("port", ["0"])[0] or 0)
            act = (qs.get("act", ["START"])[0]).upper().strip()
            body = json.dumps(snapshot(cmd, tp, act)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path in ("/", "/index.html"):
            html = HTML_PATH.read_bytes() if HTML_PATH.exists() else b"<h1>ASTRA MASTER 8350</h1>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)
            return

        self.send_response(404); self.end_headers()

if __name__ == "__main__":
    srv = ReusableServer(("0.0.0.0", PORT), MasterHandler)
    print(f"ASTRA Master Command Cockpit live on http://localhost:{PORT}")
    srv.serve_forever()
