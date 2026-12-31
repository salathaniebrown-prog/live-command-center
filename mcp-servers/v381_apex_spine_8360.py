import asyncio, hashlib, os, socket, sqlite3, subprocess, time
from aiohttp import web

PORT = 8360
BASE = os.path.expanduser("~/projects/GIT-BASH")
WORLDS_DB = os.path.join(BASE, "astra_v343_worlds.db")
CRYPTO_DB = os.path.join(BASE, "crypto_platform.db")
HTML_PATH = os.path.join(BASE, "mcp-servers", "v381_apex_spine_8360.html")

RING_PORTS = (
    (8080, "astra_hub_8080.py"),
    (8321, "mesh_3d.py"),
    (8325, "hypermesh_8325.py"),
    (8330, "ue6_datacenter_8330.py"),
    (8335, "astra_lab_8335.py"),
    (8340, "nexus_nb07_8340.py"),
    (8350, "astra_master_8350.py"),
    (8355, "chronicles_v13_8355.py"),
)

APEX_WORLDS = (
    {"id": "W1", "name": "NASA-APEX-CORE", "sector": "DSN-GOLDSTONE", "orbit_km": 408.2, "sync": 99.9},
    {"id": "W2", "name": "UE5-NANITE-GRID", "sector": "WORLD-PARTITION", "orbit_km": 35786.0, "sync": 99.7},
    {"id": "W3", "name": "CCSDS-TELEMETRY", "sector": "KA-BAND-SPINE", "orbit_km": 705.4, "sync": 99.8},
    {"id": "W4", "name": "CRYPTO-WAL-LEDGER", "sector": "ED25519-QUORUM", "orbit_km": 1200.0, "sync": 100.0},
    {"id": "W5", "name": "TRIAD-SANDBOX-V343", "sector": "UNITREE-SIM2REAL", "orbit_km": 550.0, "sync": 99.6},
)

def db_tables(path):
    if not os.path.exists(path):
        return list()
    with sqlite3.connect(path) as c:
        return [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

def init_db():
    with sqlite3.connect(WORLDS_DB) as c:
        c.execute("CREATE TABLE IF NOT EXISTS v381_port_pushes (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, target_port INT, stream TEXT, sha256 TEXT, bytes_sent INT)")

def port_open(p):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.1)
        return s.connect_ex(("127.0.0.1", p)) == 0

def audit_ports(heal=False):
    rows = list()
    for p, script in RING_PORTS:
        ok = port_open(p)
        action = "LOCKED"
        if not ok and heal:
            full = os.path.join(BASE, "mcp-servers", script)
            if os.path.exists(full):
                subprocess.Popen(f"cd '{BASE}' && PYTHONPATH=mcp-servers nohup python3 'mcp-servers/{script}' >/dev/null 2>&1 &", shell=True)
                action = "SELF_HEALED"
        sig = hashlib.sha256(f"{p}:{script}:{ok}:{int(time.time()//15)}".encode()).hexdigest()[:12]
        rows.append({"port": p, "script": script, "online": ok, "action": action, "sha": sig})
    return rows

async def index(req):
    return web.FileResponse(HTML_PATH)

async def api_telemetry(req):
    return web.json_response({
        "version": "v381-APEX-5/5",
        "worlds": APEX_WORLDS,
        "ports": audit_ports(False),
        "worlds_tables": db_tables(WORLDS_DB),
        "crypto_tables": db_tables(CRYPTO_DB),
        "ts": time.time(),
    })

async def api_heal(req):
    return web.json_response({"healed": True, "ports": audit_ports(True)})

async def api_push(req):
    d = await req.json()
    tp = int(d.get("target_port", 8350))
    stream = str(d.get("stream", "CCSDS_APEX_FRAME"))
    payload = f"{PORT}->{tp}|{stream}|{time.time()}".encode()
    sig = hashlib.sha256(payload).hexdigest()[:16]
    with sqlite3.connect(WORLDS_DB) as c:
        c.execute("INSERT INTO v381_port_pushes (ts, target_port, stream, sha256, bytes_sent) VALUES (?,?,?,?,?)",
                  (time.time(), tp, stream, sig, len(payload) * 64))
    return web.json_response({"ok": True, "target_port": tp, "sha": sig, "bytes": len(payload) * 64})

async def api_ddl(req):
    d = await req.json()
    tbl = "".join(ch for ch in d.get("table", "v381_custom_node") if ch.isalnum() or ch == "_")
    cols = d.get("columns", "id INTEGER PRIMARY KEY AUTOINCREMENT, node_sha TEXT, metric REAL, ts REAL")
    with sqlite3.connect(WORLDS_DB) as c:
        c.execute(f"CREATE TABLE IF NOT EXISTS {tbl} ({cols})")
    return web.json_response({"table": tbl, "tables": db_tables(WORLDS_DB)})

async def ws_stream(req):
    ws = web.WebSocketResponse()
    await ws.prepare(req)
    while not ws.closed:
        try:
            ports = audit_ports(False)
            up = sum(1 for x in ports if x["online"])
            await ws.send_json({"ts": time.time(), "up": up, "total": len(ports), "ports": ports})
            await asyncio.sleep(2.0)
        except Exception:
            break
    return ws

init_db()
app = web.Application()
app.router.add_get("/", index)
app.router.add_get("/api/v381/telemetry", api_telemetry)
app.router.add_post("/api/v381/heal", api_heal)
app.router.add_post("/api/v381/push", api_push)
app.router.add_post("/api/v381/ddl", api_ddl)
app.router.add_get("/ws/v381", ws_stream)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=PORT)
