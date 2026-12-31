#!/usr/bin/env python3
import hashlib, json, os, socket, sqlite3, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
VAULT_DIR = os.path.join(BASE_DIR, ".json_vault")
os.makedirs(VAULT_DIR, exist_ok=True)

DB_PATH = os.path.join(VAULT_DIR, "telemetry_spine.db")
SNAP_PATH = os.path.join(VAULT_DIR, "live_spine_telemetry.json")
PORTS = [8022, 8088, 8090, 8152, 8310, 8321, 8322, 8501]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS spine_frames (
            ts INTEGER PRIMARY KEY,
            pkt_rate INTEGER,
            load_1m REAL,
            mem_pct REAL,
            ports_online INTEGER,
            sha256 TEXT
        )
    """)
    conn.commit()
    return conn

def read_net_packets():
    total = 0
    try:
        with open("/proc/net/dev") as f:
            for line in f.readlines()[2:]:
                parts = line.split(":")
                if len(parts) == 2:
                    cols = parts[1].split()
                    if len(cols) >= 10:
                        total += int(cols[1]) + int(cols[9])
    except Exception:
        pass
    return total

def probe_ports():
    res = {}
    for p in PORTS:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.1)
        res[str(p)] = (s.connect_ex(("127.0.0.1", p)) == 0)
        s.close()
    return res

def main():
    conn = init_db()
    prev_pkts = read_net_packets()
    prev_ts = time.time()
    tick = 0

    while True:
        time.sleep(2.0)
        now = time.time()
        cur_pkts = read_net_packets()
        dt = max(0.5, now - prev_ts)
        pkt_rate = max(1, int((cur_pkts - prev_pkts) / dt))
        prev_pkts, prev_ts = cur_pkts, now

        ld1 = 0.0
        try:
            with open("/proc/loadavg") as f:
                ld1 = round(float(f.read().split()[0]), 2)
        except Exception:
            pass

        mem_pct = 0.0
        try:
            m = {}
            with open("/proc/meminfo") as f:
                for line in f:
                    k, v = line.split(":", 1)
                    m[k.strip()] = int(v.strip().split()[0])
            tot = m.get("MemTotal", 1)
            avail = m.get("MemAvailable", 0)
            mem_pct = round(((tot - avail) / tot) * 100, 1)
        except Exception:
            pass

        port_map = probe_ports()
        online = sum(1 for v in port_map.values() if v)
        ts_int = int(now)

        frame = {
            "ts": ts_int,
            "spine": "ASTRA-WAL-SPINE-V2",
            "pkt_s": pkt_rate,
            "load_1m": ld1,
            "mem_pct": mem_pct,
            "ports_online": online,
            "ports_total": len(PORTS),
            "ports": port_map
        }
        raw = json.dumps(frame, sort_keys=True).encode("utf-8")
        frame["sha256"] = hashlib.sha256(raw).hexdigest()[:16]

        tmp = SNAP_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as wf:
            json.dump(frame, wf, indent=2)
        os.replace(tmp, SNAP_PATH)

        tick += 1
        if tick % 3 == 0:
            conn.execute(
                "INSERT OR REPLACE INTO spine_frames (ts, pkt_rate, load_1m, mem_pct, ports_online, sha256) VALUES (?,?,?,?,?,?)",
                (ts_int, pkt_rate, ld1, mem_pct, online, frame["sha256"])
            )
            conn.execute("DELETE FROM spine_frames WHERE ts < ?", (ts_int - 86400,))
            conn.commit()

if __name__ == "__main__":
    main()
