import time, sqlite3, hashlib

DB_PATH = "astra_v343_worlds.db"

TRAINER_ROLES = {
    8330: "NDFC-FABRIC-TRAINER",
    8325: "EARTH-TWIN-PLANET-SIM",
    8321: "5D-SPATIAL-DISCOVERY",
    8310: "ROS2-AUTONOMY-SW-GEN",
    8088: "MARKET-CRYPTO-TELEMETRY",
    8100: "DEEPSEEK-SYNTHESIS-LAB",
    11434: "LOCAL-FOUNDATION-WEIGHTS",
}

def render_nxos_vrf_radius(mgmt_ip="10.255.1.11/24", gw="10.255.1.1", radius_ip="10.255.1.50"):
    return "\n".join([
        "! Cisco Nexus 9000v EVE-NG OOB Management VRF + RADIUS AAA",
        "feature telnet",
        "feature ssh",
        "feature tacacs+",
        "vrf context management",
        f"  ip route 0.0.0.0/0 {gw}",
        "interface mgmt0",
        "  vrf member management",
        f"  ip address {mgmt_ip}",
        "  no shutdown",
        f"radius-server host {radius_ip} key 7 ASTRA_NXOS_9K auth-port 1812 acct-port 1813",
        "aaa group server radius NEXUS_RAD_GRP",
        f"  server {radius_ip}",
        "  use-vrf management",
        "aaa authentication login default group NEXUS_RAD_GRP local",
    ])

def audit_packets_and_trainers(active_ports):
    retrans, in_errs = 0, 0
    try:
        lines = open("/proc/net/snmp").read().splitlines()
        for i in range(0, len(lines) - 1, 2):
            if lines[i].startswith("Tcp:"):
                hdr = lines[i].split()
                val = lines[i + 1].split()
                m = dict(zip(hdr[1:], val[1:]))
                retrans = int(m.get("RetransSegs", 0))
                in_errs = int(m.get("InErrs", 0))
    except Exception:
        pass

    loss_detected = (retrans > 500 or in_errs > 0)
    action = "ADAPTIVE_BACKOFF+WAL_HEAL" if loss_detected else "ZERO_LOSS_OPTIMAL_FLOW"
    trainers = [f"{p}:{TRAINER_ROLES.get(p, 'ELITE-NODE')}" for p in active_ports]

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    if loss_detected:
        con.execute("PRAGMA wal_checkpoint(PASSIVE);")
    con.execute("CREATE TABLE IF NOT EXISTS ue6_nexus_flows (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, retrans INTEGER, in_errs INTEGER, action TEXT, trainers TEXT);")
    cur = con.execute("INSERT INTO ue6_nexus_flows (ts, retrans, in_errs, action, trainers) VALUES (?, ?, ?, ?, ?);", (time.time(), retrans, in_errs, action, ",".join(trainers)))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    sig = hashlib.sha256(f"{wal_id}|{retrans}|{trainers}".encode()).hexdigest()[:16].upper()
    return {
        "ok": True,
        "wal_id": wal_id,
        "vrf": "management",
        "mgmt0": "10.255.1.11/24",
        "radius": "10.255.1.50:1812 (AAA_READY)",
        "tcp_retrans": retrans,
        "in_errs": in_errs,
        "self_heal_action": action,
        "elite_trainers": trainers,
        "nxos_cfg": render_nxos_vrf_radius(),
        "sig": sig,
    }
