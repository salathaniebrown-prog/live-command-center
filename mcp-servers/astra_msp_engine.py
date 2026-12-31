import hashlib, hmac, json, os, shutil, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
VAULT = BASE / ".json_vault"
DB_FILE = VAULT / "astra_msp_state.json"
KEY_FILE = BASE / ".ledger_hmac.key"
SLA_SEC = {"P1": 900, "P2": 3600, "P3": 14400}

def _sign(raw_str: str) -> str:
    key = KEY_FILE.read_bytes() if KEY_FILE.exists() else b"ASTRA_SOVEREIGN_MSP"
    return hmac.new(key, raw_str.encode(), hashlib.sha256).hexdigest()[:24].upper()

def probe_rmm_telemetry() -> dict:
    load_1m = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.42
    du = shutil.disk_usage(str(BASE))
    disk_pct = round((du.used / max(1, du.total)) * 100, 1)
    mcp_8310 = False
    try:
        with urllib.request.urlopen("http://127.0.0.1:8310", timeout=1.0) as r:
            mcp_8310 = (r.status == 200)
    except Exception:
        pass
    return {"load_1m": load_1m, "disk_pct": disk_pct, "mcp_8310": mcp_8310, "anchor": "GREENSBORO_NOC"}

def _enrich_sla(st: dict) -> dict:
    now = int(time.time())
    breaches = 0
    for t in st.get("tickets", []):
        if t.get("status") == "CLOSED":
            t["sla_rem_sec"] = 0
            t["sla_state"] = "MET"
            continue
        rem = int(t.get("sla_due", now + 3600)) - now
        t["sla_rem_sec"] = rem
        if rem < 0:
            t["sla_state"] = "BREACH"
            breaches += 1
        elif rem < 300:
            t["sla_state"] = "WARN"
        else:
            t["sla_state"] = "OK"
    st["sla_breaches"] = breaches
    st["rmm"] = probe_rmm_telemetry()
    return st

def load_msp_state() -> dict:
    VAULT.mkdir(exist_ok=True)
    if DB_FILE.exists():
        try:
            return _enrich_sla(json.loads(DB_FILE.read_text(errors="ignore")))
        except Exception:
            pass
    now = int(time.time())
    init_state = {
        "engine": "ASTRA_SOVEREIGN_MSP_V3",
        "clients": ["GREENSBORO NOC", "ASTRA CORE", "ALSTRA LABS", "CARBON MESH"],
        "boards": ["NOC-CRITICAL", "GSO-FIELD", "AI-INFRA", "CRYPTO-SEC"],
        "tickets": [
            {"id": "MSP-1001", "board": "NOC-CRITICAL", "client": "ASTRA CORE", "summary": "5-Node Mesh & 8310/8321 Telemetry Heartbeat", "priority": "P1", "status": "ACTIVE", "ts": now, "sla_due": now + 900},
            {"id": "MSP-1002", "board": "GSO-FIELD", "client": "GREENSBORO NOC", "summary": "RF Proximity & Solar Spine Calibration", "priority": "P2", "status": "OPEN", "ts": now, "sla_due": now + 3600}
        ],
        "assets": [
            {"hostname": "CARBON-GSO", "client": "GREENSBORO NOC", "status": "ONLINE"},
            {"hostname": "ASTRA-DC", "client": "ASTRA CORE", "status": "ONLINE"},
            {"hostname": "ALSTRA-SF", "client": "ALSTRA LABS", "status": "ONLINE"},
            {"hostname": "NEON-LON", "client": "CARBON MESH", "status": "ONLINE"}
        ]
    }
    return save_msp_state(init_state)

def _speak_p1(msg: str):
    import shutil, subprocess
    if shutil.which("termux-tts-speak"):
        try:
            subprocess.Popen(["termux-tts-speak", f"Astra Alert: {msg}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

def ingest_node_heartbeat(node_id: str, load_1m: float = 0.0, disk_pct: float = 0.0) -> dict:
    st = load_msp_state()
    now = int(time.time())
    nid = node_id.strip().upper() or "REMOTE-NODE"
    assets = st.setdefault("assets", [])
    found = False
    for a in assets:
        if a.get("hostname", "").upper() == nid:
            a.update({"status": "ONLINE", "load_1m": load_1m, "disk_pct": disk_pct, "last_seen": now})
            found = True
    if not found:
        assets.append({"hostname": nid, "client": "CARBON MESH", "status": "ONLINE", "load_1m": load_1m, "disk_pct": disk_pct, "last_seen": now})
    return save_msp_state(st)

def evaluate_rmm_alerts(st: dict) -> dict:
    rmm = st.get("rmm") or probe_rmm_telemetry()
    now = int(time.time())
    alerts = []
    if not rmm.get("mcp_8310", True):
        alerts.append(("RMM-MCP-8310", "MCP Port 8310 Unreachable — Auto-Recovery Required"))
    if float(rmm.get("load_1m", 0)) > 4.0:
        alerts.append(("RMM-CPU-LOAD", f"High 1m CPU Load ({rmm['load_1m']}) on GREENSBORO_NOC"))
    if float(rmm.get("disk_pct", 0)) > 99.5:
        alerts.append(("RMM-DISK-CAP", f"Disk Capacity Alert ({rmm['disk_pct']}%) on Local Storage"))
    open_tags = {t.get("rmm_tag") for t in st.get("tickets", []) if t.get("status") != "CLOSED" and t.get("rmm_tag")}
    for tag, msg in alerts:
        if tag not in open_tags:
            next_id = f"MSP-{1001 + len(st['tickets'])}"
            st["tickets"].insert(0, {
                "id": next_id,
                "rmm_tag": tag,
                "board": "NOC-CRITICAL",
                "client": "GREENSBORO NOC",
                "summary": msg,
                "priority": "P1",
                "status": "OPEN",
                "ts": now,
                "sla_due": now + SLA_SEC["P1"]
            })
            _speak_p1(msg)
    return st

def resolve_rmm_on_heal() -> dict:
    st = load_msp_state()
    now = int(time.time())
    healed = 0
    for t in st.get("tickets", []):
        if t.get("status") != "CLOSED" and t.get("rmm_tag"):
            t["status"] = "CLOSED"
            t["closed_ts"] = now
            t["resolution"] = "AUTO_HEALED_BY_5NODE_SYNC"
            healed += 1
    st["last_heal_ts"] = now
    st["last_healed_count"] = healed
    return save_msp_state(st)

def save_msp_state(state: dict) -> dict:
    VAULT.mkdir(exist_ok=True)
    _enrich_sla(state)
    evaluate_rmm_alerts(state)
    state["open_tickets"] = sum(1 for t in state.get("tickets", []) if t.get("status") != "CLOSED")
    state["updated_ts"] = int(time.time())
    body = json.dumps({k: v for k, v in state.items() if k != "hmac24"}, sort_keys=True)
    state["hmac24"] = _sign(body)
    DB_FILE.write_text(json.dumps(state, indent=2) + chr(10))
    return state

def create_ticket(summary: str, client: str = "GREENSBORO NOC", board: str = "NOC-CRITICAL", priority: str = "P2") -> dict:
    st = load_msp_state()
    now = int(time.time())
    pri = priority.upper()
    next_id = f"MSP-{1001 + len(st['tickets'])}"
    st["tickets"].insert(0, {
        "id": next_id,
        "board": board.upper(),
        "client": client.upper(),
        "summary": summary.strip(),
        "priority": pri,
        "status": "OPEN",
        "ts": now,
        "sla_due": now + SLA_SEC.get(pri, 3600)
    })
    return save_msp_state(st)

def close_ticket(ticket_id: str) -> dict:
    st = load_msp_state()
    for t in st["tickets"]:
        if t["id"].upper() == ticket_id.strip().upper():
            t["status"] = "CLOSED"
            t["closed_ts"] = int(time.time())
    return save_msp_state(st)

if __name__ == "__main__":
    print(json.dumps(load_msp_state(), indent=2))
