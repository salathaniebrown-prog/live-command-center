#!/usr/bin/env python3
import os, json, time, glob, math, signal, socket, sqlite3, hashlib, subprocess, urllib.parse, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8330
DB_PATH = "astra_v343_worlds.db"
HTML_PATH = Path("mcp-servers/ue6_datacenter_8330.html")

DATALAYER_SCRIPTS = {
    8321: ["mcp-servers/mesh_3d.py"],
    8310: ["git_bash_mcp.py", "mcp-servers/git_bash_mcp.py"],
    8088: ["mcp-servers/neuro_gateway.py", "api_sync_bridge.py"],
    8100: ["mcp-servers/dseek_bridge.py", "mcp-servers/ollama_bridge.py"],
}

class ReusableThreadingServer(ThreadingHTTPServer):
    allow_reuse_address = True

def probe_port(item):
    name, port = item
    t0 = time.perf_counter()
    s = socket.socket()
    s.settimeout(0.15)
    ok = (s.connect_ex(("localhost", port)) == 0)
    s.close()
    ms = round((time.perf_counter() - t0) * 1000, 1) if ok else -1
    return {"name": name, "port": port, "online": ok, "ms": ms}

def fetch_json_fast(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "UE6-NDFC-8330"})
        with urllib.request.urlopen(req, timeout=0.4) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

def set_datalayer_state(port, target_state):
    tmp_dir = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"
    os.makedirs(tmp_dir, exist_ok=True)
    candidates = DATALAYER_SCRIPTS.get(port, [])
    matched = next((c for c in candidates if os.path.exists(c)), candidates[0] if candidates else "")
    if target_state == "UNLOADED":
        for pat in candidates:
            base = os.path.basename(pat)
            if not base:
                continue
            regex = "[" + base[0] + "]" + base[1:]
            try:
                out = subprocess.check_output(["pgrep", "-f", regex], text=True).strip()
                for pid_s in out.splitlines():
                    os.kill(int(pid_s), signal.SIGTERM)
            except Exception:
                pass
        time.sleep(0.3)
    elif target_state == "ACTIVATED" and matched and os.path.exists(matched):
        if not probe_port(("CHK", port))["online"]:
            lf = open(f"{tmp_dir}/astra_{port}.log", "ab")
            subprocess.Popen(["python3", matched], stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
            time.sleep(0.5)
    return gather_telemetry(f"DL_{target_state}:{port}")

def gather_telemetry(action_cmd="STREAM", vni=10010):
    now_t = time.time()
    services = [
        ("HYPERMESH-GW", 8325),
        ("MESH-3D-COCKPIT", 8321),
        ("GIT-BASH-MCP", 8310),
        ("NEURO-GATEWAY", 8088),
        ("SPATIAL-MUX", 8090),
        ("DSEEK-BRIDGE", 8100),
        ("OLLAMA-LOCAL", 11434),
    ]
    with ThreadPoolExecutor(max_workers=7) as ex:
        svc_list = list(ex.map(probe_port, services))

    htop_data = fetch_json_fast("http://localhost:8325/api/v396/htop7")
    moe_data = fetch_json_fast("http://localhost:8325/api/v401/moe_lru")

    cores = os.cpu_count() or 8
    mem_pct = 0.0
    try:
        mt, ma = 1, 1
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemTotal:"): mt = max(1, int(ln.split()[1]))
            elif ln.startswith("MemAvailable:"): ma = int(ln.split()[1])
        mem_pct = round(100.0 * (1.0 - ma / float(mt)), 1)
    except Exception:
        pass

    temp_c = 37.5
    for tz in glob.glob("/sys/class/thermal/thermal_zone*/temp")[:4]:
        try:
            v = int(open(tz).read().strip())
            if v > 1000: v = v / 1000.0
            if 20.0 < v < 95.0:
                temp_c = round(v, 1)
                break
        except Exception:
            pass

    online_cnt = sum(1 for s in svc_list if s["online"])
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    if action_cmd in ("WAL_CHECKPOINT", "HEAL_WORKFLOWS"):
        con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    con.execute("CREATE TABLE IF NOT EXISTS ue6_ndfc_8330 (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, cmd TEXT, vni INTEGER, online_cnt INTEGER);")
    cur = con.execute("INSERT INTO ue6_ndfc_8330 (ts, cmd, vni, online_cnt) VALUES (?, ?, ?, ?);", (now_t, action_cmd, vni, online_cnt))
    wal_id = cur.lastrowid
    tables = len(con.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall())
    con.commit()
    con.close()

    dim5 = [round(math.sin(now_t + i * 0.85), 3) for i in range(5)]
    sig = hashlib.sha256(f"{wal_id}|{online_cnt}|{vni}|{now_t}".encode()).hexdigest()[:16].upper()

    return {
        "ok": True,
        "port": PORT,
        "wal_id": wal_id,
        "cmd": action_cmd,
        "online": online_cnt,
        "total": len(svc_list),
        "services": svc_list,
        "cores": cores,
        "mem_pct": mem_pct,
        "temp_c": temp_c,
        "tables": tables,
        "htop": htop_data.get("htop", "python3:8330 | python3:8325"),
        "moe_hit": moe_data.get("hit_pct", 93.8),
        "moe_ns": moe_data.get("ns_layer", 420),
        "ndfc": {
            "fabric": "LUMABRI-VXLAN-EVPN",
            "spine_leaf": f"2-SPINE / 6-LEAF ({online_cnt} GW UP)",
            "active_vni": vni,
            "poap_state": "PROVISIONED" if "NDFC" in action_cmd else "SYNCED",
            "pue": round(1.08 + (mem_pct / 1000.0), 3),
            "grafana_scrape": "15s // PROMETHEUS_OK"
        },
        "ue6": {
            "clusters": 16384 + (online_cnt * 1024),
            "draw_calls": max(6, 38 - (online_cnt * 4)),
            "dim5": dim5
        },
        "sig": sig
    }

class UE6Handler(BaseHTTPRequestHandler):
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

        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/ue6/nexus_vrf":
            from ue6_ndfc_nexus_8330 import audit_packets_and_trainers
            up_ports = [s["port"] for s in gather_telemetry("NEXUS_VRF")["services"] if s["online"]]
            payload = json.dumps(audit_packets_and_trainers(up_ports)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == "/api/ue6/vlm_vision":
            from ue6_vlm_cv_8330 import run_vlm_pipeline
            snap = gather_telemetry("VLM_CV_SCAN")
            payload = json.dumps(run_vlm_pipeline(snap["services"], snap["mem_pct"], snap["temp_c"])).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == "/api/ue6/datalayer":
            qs = urllib.parse.parse_qs(parsed.query)
            port = int(qs.get("port", ["0"])[0] or 0)
            state = (qs.get("state", ["ACTIVATED"])[0]).upper().strip()
            self.server._ue6_cache = None
            payload = json.dumps(set_datalayer_state(port, state)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == "/ws/dc":
            import select
            from ue6_ws_plotly_8330 import ws_accept_key, ws_encode_frame, ws_read_frame, probe_docker_cluster
            sec_key = self.headers.get("Sec-WebSocket-Key", "")
            if not sec_key:
                self.send_response(400)
                self.end_headers()
                return
            self.send_response(101, "Switching Protocols")
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", ws_accept_key(sec_key))
            self.end_headers()
            self.close_connection = True
            last_push = 0.0
            try:
                while True:
                    rlist, _, _ = select.select([self.rfile], [], [], 0.25)
                    if rlist:
                        op, data = ws_read_frame(self.rfile)
                        if op is None or op == 0x8:
                            break
                        if op == 0x9:
                            self.wfile.write(ws_encode_frame(data, 0xA))
                            self.wfile.flush()
                        elif op == 0x1:
                            msg = data.decode("utf-8", "ignore").strip()
                            if msg.startswith("DL:"):
                                _, p_s, st = msg.split(":", 2)
                                snap = set_datalayer_state(int(p_s), st)
                            else:
                                snap = gather_telemetry(msg or "WS_CMD")
                            snap["docker"] = probe_docker_cluster()
                            self.wfile.write(ws_encode_frame(json.dumps(snap).encode("utf-8"), 0x1))
                            self.wfile.flush()
                            last_push = time.time()
                    if time.time() - last_push >= 2.5:
                        snap = gather_telemetry("WS_STREAM")
                        snap["docker"] = probe_docker_cluster()
                        self.wfile.write(ws_encode_frame(json.dumps(snap).encode("utf-8"), 0x1))
                        self.wfile.flush()
                        last_push = time.time()
            except Exception:
                pass
            return

        if parsed.path == "/api/ue6/feed":
            qs = urllib.parse.parse_qs(parsed.query)
            cmd = (qs.get("cmd", ["STREAM"])[0]).upper().strip()
            vni = int(qs.get("vni", ["10010"])[0] or 10010)
            now_t = time.time()
            cached = getattr(self.server, "_ue6_cache", None)
            if cmd == "STREAM" and cached and (now_t - cached[0]) < 3.0:
                payload = cached[1]
            else:
                payload = json.dumps(gather_telemetry(cmd, vni)).encode("utf-8")
                if cmd == "STREAM":
                    self.server._ue6_cache = (now_t, payload)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == "/metrics":
            d = gather_telemetry("PROM_SCRAPE")
            prom = (
                f"# HELP astra_dc_nodes_online Active GIT-BASH workflow ports\n"
                f"# TYPE astra_dc_nodes_online gauge\n"
                f"astra_dc_nodes_online {d['online']}\n"
                f"astra_dc_mem_percent {d['mem_pct']}\n"
                f"astra_dc_temp_celsius {d['temp_c']}\n"
                f"astra_dc_pue_ratio {d['ndfc']['pue']}\n"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(prom)
            return

        if parsed.path in ("/", "/index.html"):
            html = HTML_PATH.read_bytes() if HTML_PATH.exists() else b"<h1>UE6 NDFC 8330</h1>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)
            return

        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    srv = ReusableThreadingServer(("0.0.0.0", PORT), UE6Handler)
    print(f"UE6 + NDFC Data Center Hub listening on http://localhost:{PORT}")
    srv.serve_forever()
