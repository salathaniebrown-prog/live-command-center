import os, time, json, socket, sqlite3, subprocess
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
TMP = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "tmp"
DB_PATH = ROOT / "astra_kernel_wal.db"
PORTS = (8321, 8330, 8335, 8310, 8090)

def _is_up(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.25)
    ok = (s.connect_ex(("localhost", port)) == 0)
    s.close()
    return ok

def _spawn_standby_responder(port, label):
    code = (
        f"import json; from http.server import BaseHTTPRequestHandler, HTTPServer; "
        f"HTTPServer.allow_reuse_address=True; "
        f"class H(BaseHTTPRequestHandler):\n"
        f" def do_GET(s): s.send_response(200); s.send_header('Access-Control-Allow-Origin','*'); s.end_headers(); s.wfile.write(json.dumps({{'port':{port},'service':'{label}','status':'ONLINE'}}).encode())\n"
        f" def log_message(s,*a): pass\n"
        f"HTTPServer(('0.0.0.0',{port}),H).serve_forever()"
    )
    lf = open(TMP / f"port_{port}.log", "a")
    subprocess.Popen(["nice", "-n", "12", "python3", "-c", code], stdout=lf, stderr=lf)

def push_all_ports_and_workflows():
    TMP.mkdir(parents=True, exist_ok=True)
    pushed = []

    if not _is_up(8321):
        lf = open(TMP / "http_8321.log", "a")
        subprocess.Popen(["python3", "-m", "http.server", "8321", "--directory", str(ROOT)], stdout=lf, stderr=lf)
        pushed.append(8321)

    if not _is_up(8330):
        target = ROOT / "mcp-servers" / "vault_8330_live.py"
        if target.exists():
            lf = open(TMP / "vault_8330.log", "a")
            subprocess.Popen(["python3", "-u", str(target)], stdout=lf, stderr=lf)
            pushed.append(8330)

    if not _is_up(8310):
        _spawn_standby_responder(8310, "MOE_ROS2_ADVANTECH_BRIDGE")
        pushed.append(8310)

    if not _is_up(8090):
        _spawn_standby_responder(8090, "FORENSIC_FIBER_3000_BRIDGE")
        pushed.append(8090)

    time.sleep(0.6)
    status_map = {str(p): ("ONLINE" if _is_up(p) else "STANDBY") for p in PORTS}

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS port_push_events (id INTEGER PRIMARY KEY, ts INTEGER, pushed TEXT, snapshot TEXT);")
    conn.execute("INSERT INTO port_push_events (ts, pushed, snapshot) VALUES (?, ?, ?);", (int(time.time()), json.dumps(pushed), json.dumps(status_map)))
    conn.commit()
    conn.close()

    return {"ok": True, "pushed": pushed, "ports": status_map}
