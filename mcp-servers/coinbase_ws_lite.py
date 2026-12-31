import base64, hashlib, json, os, socket, sqlite3, ssl, struct, time
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/projects/GIT-BASH/crypto_platform.db")
HOST = "advanced-trade-ws.coinbase.com"
PAIRS = ["BTC-USD", "ETH-USD", "SOL-USD"]

def init_db():
    con = sqlite3.connect(str(DB_PATH), timeout=5.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("""
        CREATE TABLE IF NOT EXISTS market_ticks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            product_id TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)
    con.commit()
    return con

def ws_connect():
    raw = socket.create_connection((HOST, 443), timeout=10)
    ctx = ssl.create_default_context()
    s = ctx.wrap_socket(raw, server_hostname=HOST)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (
        f"GET / HTTP/1.1\r\nHost: {HOST}\r\nUpgrade: websocket\r\n"
        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    ).encode()
    s.sendall(req)
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(1024)
        if not chunk:
            raise ConnectionError("Handshake closed")
        resp += chunk
    if b"101 " not in resp.split(b"\r\n", 1)[0]:
        raise ConnectionError("WS upgrade failed")
    return s

def ws_send_text(s, text):
    payload = text.encode("utf-8")
    mask = os.urandom(4)
    length = len(payload)
    if length < 126:
        hdr = bytes([0x81, 0x80 | length]) + mask
    else:
        hdr = bytes([0x81, 0x80 | 126]) + struct.pack("!H", length) + mask
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    s.sendall(hdr + masked)

def ws_recv_frame(s):
    def read_n(n):
        buf = b""
        while len(buf) < n:
            part = s.recv(n - len(buf))
            if not part:
                raise ConnectionError("EOF")
            buf += part
        return buf
    h = read_n(2)
    opcode = h[0] & 0x0F
    length = h[1] & 0x7F
    if length == 126:
        length = struct.unpack("!H", read_n(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", read_n(8))[0]
    data = read_n(length)
    return opcode, data

def run():
    con = init_db()
    writes = 0
    while True:
        s = None
        try:
            s = ws_connect()
            s.settimeout(25)
            ws_send_text(s, json.dumps({"type": "subscribe", "product_ids": PAIRS, "channel": "ticker"}))
            while True:
                op, data = ws_recv_frame(s)
                if op == 8:
                    break
                if op == 9:
                    s.sendall(b"\x8A\x00")
                    continue
                if op == 1:
                    msg = json.loads(data.decode("utf-8", errors="ignore"))
                    for ev in msg.get("events", []):
                        for tk in ev.get("tickers", []):
                            pid = tk.get("product_id")
                            prc = tk.get("price")
                            if pid in PAIRS and prc:
                                con.execute("INSERT INTO market_ticks (ts, product_id, price) VALUES (?, ?, ?)", (time.time(), pid, float(prc)))
                                writes += 1
                                if writes % 10 == 0:
                                    con.commit()
                                if writes % 250 == 0:
                                    con.execute("DELETE FROM market_ticks WHERE id NOT IN (SELECT id FROM market_ticks ORDER BY id DESC LIMIT 500)")
                                    con.commit()
        except Exception:
            time.sleep(3)
        finally:
            if s:
                try:
                    s.close()
                except Exception:
                    pass

if __name__ == "__main__":
    run()
