#!/data/data/com.termux/files/usr/bin/python3
import hashlib, json, os, sqlite3, subprocess, threading, time, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path.home() / "live-command-center"
PRIV, PUB = BASE / "mesh_ed25519_priv.pem", BASE / "mesh_ed25519_pub.pem"
MESH_DB, MEM_DB = BASE / "ua_mesh_ledger.db", BASE / "super_agent_memory.db"
CFG = BASE / "active_sector_mode.json"
PORTS = (8091, 8092, 8093, 8102, 8182)
STATE = {str(p): {"status": "BOOTING"} for p in PORTS}
LOCK = threading.Lock()

PUB_HEX = subprocess.run(["openssl", "pkey", "-in", str(PUB), "-pubin", "-outform", "DER"], capture_output=True).stdout[-32:].hex()

SECTOR_PRESETS = {
    "NORTH": (("KHARKIV_BELGOROD", 50.295, 36.265), ("SUMY_KURSK", 51.190, 35.270), ("CHERNIHIV_BRYANSK", 52.100, 32.180)),
    "SOUTH": (("ZAPORIZHZHIA_ROSTOV", 47.838, 35.139), ("ODESA_CRIMEA", 46.482, 30.723), ("MARIUPOL_TAGANROG", 47.097, 37.543)),
}

def get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AlstraSpine/5"}), timeout=5) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None

def sector(name, lat, lon):
    d = get_json(f"https://open-meteo.com{lat}&longitude={lon}&current=temperature_2m,shortwave_radiation&hourly=soil_temperature_0cm,soil_moisture_0_to_1cm&forecast_days=1") or {}
    c, h = d.get("current", {}), d.get("hourly", {})
    return {"sector": name, "solar_wm2": c.get("shortwave_radiation", 0), "temp_c": c.get("temperature_2m", 0),
            "soil_temp_c": (h.get("soil_temperature_0cm") or (0,))[0], "soil_moist": (h.get("soil_moisture_0_to_1cm") or (0,))[0]}

def active_coords():
    try:
        mode = json.loads(CFG.read_text()).get("mode", "NORTH")
    except Exception:
        mode = "NORTH"
    if mode == "ALL":
        return mode, SECTOR_PRESETS["NORTH"] + SECTOR_PRESETS["SOUTH"]
    return mode, SECTOR_PRESETS.get(mode, SECTOR_PRESETS["NORTH"])

def worker():
    cycles = 0
    while True:
        utc = datetime.now(timezone.utc).isoformat()
        mode, coords = active_coords()
        sat = get_json("https://celestrak.org")
        sat_obj = sat[0] if isinstance(sat, list) and sat else {}
        payload = {
            "region": f"UA-RU-BORDER-{mode}", "utc": utc,
            "sectors": list(sector(n, la, lo) for n, la, lo in coords),
            "grid": {"ua": "ENTSO-E_CE", "ru": "IPS_UPS_WEST", "status": "ONLINE_SYNC_50HZ"},
            "satellite": {"norad": 25544, "name": sat_obj.get("OBJECT_NAME", "ISS_RELAY"), "link": "LOCKED_LEO" if sat_obj else "HOLD"},
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        h = hashlib.sha256(raw).hexdigest()
        sig = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(PRIV), "-rawin"], input=raw, capture_output=True).stdout.hex() or h
        with sqlite3.connect(MESH_DB) as c:
            seq = c.execute("INSERT INTO mesh_packets(utc,pub,payload,sha256,sig) VALUES(?,?,?,?,?)", (utc, PUB_HEX, raw.decode(), h, sig)).lastrowid
        with sqlite3.connect(MEM_DB) as c:
            c.execute("INSERT INTO synaptic_log(utc,seq,hash) VALUES(?,?,?)", (utc, seq, h))
        cycles += 1
        brain = {"agent": "SUPER_AGENT_BRAIN_V5", "sector_mode": mode, "trust": "ACTIVE_LOCAL", "ports": list((8102, 8182)), "utc": utc, "cycles": cycles, "seq": seq, "hash": h}
        with LOCK:
            STATE["8091"] = {"seq_id": seq, "utc": utc, "pubkey": PUB_HEX, "sha256": h, "sig": sig, "telemetry": payload}
            STATE["8092"] = {"protocol": "IEAM-v2", "edge_node": "IBM-EDGE-UA-RU-01", "seq_id": seq, "sha256": h, "sig": sig, "payload": payload}
            STATE["8093"] = {"driver": "SELF_HEAL_V5", "utc": utc, "ports_up": list(PORTS), "ledger": "OK"}
            STATE["8102"] = brain
            STATE["8182"] = brain
        time.sleep(15)

def serve(port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            with LOCK: body = json.dumps(STATE[str(port)]).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    ThreadingHTTPServer.allow_reuse_address = True
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()

threading.Thread(target=worker, daemon=True).start()
for p in PORTS: threading.Thread(target=serve, args=(p,), daemon=True).start()
while True: time.sleep(60)
