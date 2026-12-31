import os, math, json, time, hmac, socket, hashlib, sqlite3, threading
from pathlib import Path

DB_PATH = "astra_v343_worlds.db"
CLOUD_DIR = Path("sovereign_cloud")
KEY_PATH = Path(os.path.expanduser("~/.sigame/sovereign_node.key"))
UDP_PORT = 8360

# Greensboro, NC ground station coordinates
GSO_LAT = 36.0726
GSO_LON = -79.7920

# Local Keplerian orbital elements (name, inc_deg, alt_km, period_min, raan_offset)
SATELLITES = (
    ("ISS-ZARYA", 51.64, 418.0, 92.9, 12.0),
    ("STARLINK-D2C-01", 53.05, 550.0, 95.6, 84.0),
    ("IRIDIUM-NEXT-142", 86.40, 780.0, 100.4, 165.0),
    ("NOAA-20-POLAR", 98.70, 824.0, 101.4, 240.0),
)

def get_sovereign_key():
    KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not KEY_PATH.exists():
        KEY_PATH.write_bytes(os.urandom(32))
    return KEY_PATH.read_bytes()

def compute_overhead_passes(now_t=None):
    t = now_t or time.time()
    passes = []
    for name, inc, alt_km, period_min, raan in SATELLITES:
        phase = ((t / 60.0) / period_min) * 2.0 * math.pi + math.radians(raan)
        sub_lat = inc * math.sin(phase)
        sub_lon = ((math.degrees(phase) + raan) % 360.0) - 180.0
        dlat = math.radians(sub_lat - GSO_LAT)
        dlon = math.radians(sub_lon - GSO_LON)
        a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(GSO_LAT)) * math.cos(math.radians(sub_lat)) * math.sin(dlon / 2) ** 2
        ground_km = 6371.0 * 2.0 * math.asin(min(1.0, math.sqrt(a)))
        slant_km = round(math.hypot(ground_km, alt_km), 1)
        elev_deg = round(max(-15.0, math.degrees(math.atan2(alt_km - (ground_km ** 2) / 12742.0, max(1.0, ground_km)))), 1)
        doppler_khz = round(-42.5 * math.cos(phase) * (7.66 / 300000.0) * 1e6, 2)
        passes.append({
            "sat": name,
            "elev_deg": elev_deg,
            "slant_km": slant_km,
            "doppler_khz": doppler_khz,
            "link": "IN_VIEW_LOCK" if elev_deg > 5.0 else "HORIZON_TRACK",
        })
    passes.sort(key=lambda x: x["elev_deg"], reverse=True)
    return passes

def put_sovereign_blob(label, payload_obj):
    CLOUD_DIR.mkdir(parents=True, exist_ok=True)
    key = get_sovereign_key()
    raw = json.dumps({"label": label, "ts": time.time(), "data": payload_obj}, sort_keys=True).encode("utf-8")
    cid = hashlib.sha256(raw).hexdigest()
    mac = hmac.new(key, raw, hashlib.sha256).hexdigest()[:24]
    blob_path = CLOUD_DIR / f"{cid[:24]}.json"
    blob_path.write_bytes(raw)
    return {"cid": "astra://" + cid[:24], "hmac": mac, "bytes": len(raw), "blobs_total": len(list(CLOUD_DIR.glob("*.json")))}

def _udp_tunnel_loop():
    key = get_sovereign_key()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("0.0.0.0", UDP_PORT))
    except Exception:
        return
    while True:
        try:
            data, addr = sock.recvfrom(4096)
            sig = hmac.new(key, data, hashlib.sha256).hexdigest()[:16].encode("utf-8")
            ack = b"ASTRA-TUNNEL-ACK:" + sig + b":" + str(round(time.time(), 2)).encode("utf-8")
            sock.sendto(ack, addr)
        except Exception:
            time.sleep(0.1)

_tunnel_started = False
def ensure_udp_tunnel():
    global _tunnel_started
    if not _tunnel_started:
        _tunnel_started = True
        threading.Thread(target=_udp_tunnel_loop, daemon=True).start()

def step_orbital_cloud(note="GREENSBORO_ORBITAL_SYNC"):
    ensure_udp_tunnel()
    passes = compute_overhead_passes()
    blob = put_sovereign_blob(note, {"ground": "GREENSBORO-NC", "top_sat": passes[0]})

    # Self-ping UDP tunnel :8360 to measure real local tunnel RTT
    t0 = time.perf_counter()
    tunnel_ack = "UDP_8360_READY"
    try:
        c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        c.settimeout(0.2)
        c.sendto(b"PING_SOVEREIGN_TUNNEL", ("localhost", UDP_PORT))
        resp, _ = c.recvfrom(512)
        c.close()
        tunnel_ack = resp.decode("utf-8", "ignore")
    except Exception:
        pass
    rtt_ms = round((time.perf_counter() - t0) * 1000, 2)

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("CREATE TABLE IF NOT EXISTS orbital_sovereign_cloud (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, top_sat TEXT, elev REAL, cid TEXT);")
    cur = con.execute("INSERT INTO orbital_sovereign_cloud (ts, top_sat, elev, cid) VALUES (?, ?, ?, ?);", (time.time(), passes[0]["sat"], passes[0]["elev_deg"], blob["cid"]))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    return {
        "ok": True,
        "wal_id": wal_id,
        "tokens_required": 0,
        "ground": "GREENSBORO, NC (36.07N, 79.79W)",
        "tunnel": {"port": UDP_PORT, "rtt_ms": rtt_ms, "ack": tunnel_ack},
        "cloud": blob,
        "satellites": passes,
    }
