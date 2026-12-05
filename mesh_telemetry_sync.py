import os, gc, time, json, socket, hashlib, sqlite3, threading, base64, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from mesh_hmac_verify import sign_payload, load_key

BASE_DIR = os.path.expanduser("~/live-command-center")
STATE_FILE = os.path.join(BASE_DIR, "state", "mesh_30d_ledger.json")
NODES = [
    ("core-8088", "http://127.0.0.1:8088"),
    ("gateway-8090", "http://127.0.0.1:8090"),
    ("sentinel-8102", "http://127.0.0.1:8102"),
    ("hud-8108", "http://127.0.0.1:8108"),
    ("local-8152", "http://127.0.0.1:8152"),
    ("agent-8443", "http://127.0.0.1:8443")
]
WS_CLIENTS, WS_LOCK, LAST_FRAME = set(), threading.Lock(), ""

class KeyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if self.path == "/key":
            self.wfile.write(json.dumps({"key": load_key().decode()}).encode())
        else:
            self.wfile.write((LAST_FRAME or "{}").encode())
    def log_message(self, *a): return

def ws_frame(msg):
    d = msg.encode("utf-8")
    n = len(d)
    if n < 126: return bytes([0x81, n]) + d
    if n < 65536: return bytes([0x81, 126]) + n.to_bytes(2, "big") + d
    return bytes([0x81, 127]) + n.to_bytes(8, "big") + d

def handle_ws(conn):
    try:
        req = conn.recv(2048).decode("utf-8", "ignore")
        key = next((l.split(":",1)[1].strip() for l in req.split("\r\n") if l.lower().startswith("sec-websocket-key:")), "")
        if not key: return conn.close()
        acc = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        conn.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {acc}\r\n\r\n".encode())
        if LAST_FRAME: conn.sendall(ws_frame(LAST_FRAME))
        with WS_LOCK: WS_CLIENTS.add(conn)
        while conn.recv(64): pass
    except Exception: pass
    finally:
        with WS_LOCK: WS_CLIENTS.discard(conn)
        try: conn.close()
        except Exception: pass

def start_servers():
    threading.Thread(target=lambda: HTTPServer(("127.0.0.1", 8097), KeyHandler).serve_forever(), daemon=True).start()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 8095))
    srv.listen(16)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle_ws, args=(c,), daemon=True).start()

def get_ram():
    m = {l.split()[0].rstrip(":"): int(l.split()[1]) for l in open("/proc/meminfo")}
    return round(((m["MemTotal"] - m["MemAvailable"]) / m["MemTotal"]) * 100.0, 1)

def probe():
    res = {}
    for name, url in NODES:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as r: res[name] = r.status
        except Exception: res[name] = "OFFLINE"
    return res

def sync():
    global LAST_FRAME
    prev, cyc = "0" * 64, 0
    if os.path.exists(STATE_FILE):
        try:
            old = json.load(open(STATE_FILE))
            prev, cyc = old.get("mesh_hash", prev), old.get("cycle", 0)
        except Exception: pass
    cyc += 1
    ram, nodes = get_ram(), probe()
    mhash = hashlib.sha256(f"{cyc}|{prev}|{ram}|{json.dumps(nodes, sort_keys=True)}".encode()).hexdigest()
    pkt = sign_payload({"window_days": 30, "cycle": cyc, "ram_pct": ram, "mesh_hash": mhash, "prev_hash": prev, "nodes": nodes})
    LAST_FRAME = json.dumps(pkt, separators=(",", ":"))
    with open(STATE_FILE + ".tmp", "w") as f: f.write(LAST_FRAME)
    os.replace(STATE_FILE + ".tmp", STATE_FILE)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.sendto(LAST_FRAME.encode(), ("127.0.0.1", 8096))
    udp.sendto(LAST_FRAME.encode(), ("127.0.0.1", 8099))
    udp.close()
    with WS_LOCK:
        for c in list(WS_CLIENTS):
            try: c.sendall(ws_frame(LAST_FRAME))
            except Exception: WS_CLIENTS.discard(c)
    gc.collect()

if __name__ == "__main__":
    threading.Thread(target=start_servers, daemon=True).start()
    while True:
        sync()
        time.sleep(30)
