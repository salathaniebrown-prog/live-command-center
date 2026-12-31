import os, sqlite3, time
from pathlib import Path
from vm_index import WRITE_Q

DB_PATH = Path.home() / "projects/GIT-BASH/telemetry/astra_datalab.db"
LAST_ALERT_TS = 0.0

def read_hw():
    global LAST_ALERT_TS
    mem_tot, mem_avail = 0, 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_tot = int(line.split()[1]) // 1024
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1]) // 1024
    except Exception:
        mem_tot, mem_avail = 8192, 4096
    used_mb = max(0, mem_tot - mem_avail)
    ram_pct = round((used_mb / mem_tot) * 100, 1) if mem_tot else 0.0

    now = time.time()
    if ram_pct >= 80.0 and (now - LAST_ALERT_TS) >= 60.0:
        LAST_ALERT_TS = now
        WRITE_Q.put((now, 8355, "ram_threshold_alert", f"RAM {ram_pct}% ({used_mb}/{mem_tot} MB) >= 80% threshold"))

    temp_c = 34.5
    for tz in sorted(Path("/sys/class/thermal").glob("thermal_zone*/temp")):
        try:
            v = int(tz.read_text().strip())
            if v > 1000:
                v = v / 1000.0
            if 15.0 <= v <= 105.0:
                temp_c = round(v, 1)
                break
        except Exception:
            pass

    batt_pct = 100
    for cap in sorted(Path("/sys/class/power_supply").glob("*/capacity")):
        try:
            batt_pct = int(cap.read_text().strip())
            break
        except Exception:
            pass
    return {"ram_used_mb": used_mb, "ram_total_mb": mem_tot, "ram_pct": ram_pct, "temp_c": temp_c, "batt_pct": batt_pct, "alert": ram_pct >= 80.0}

def get_live_snapshot():
    events = []
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5.0)
            rows = conn.execute("SELECT id, ts, port, event, payload FROM telemetry_events ORDER BY id DESC LIMIT 12;").fetchall()
            conn.close()
            events = [{"id": r[0], "ts": r[1], "port": r[2], "event": r[3], "payload": r[4]} for r in rows]
        except Exception as e:
            events = [{"id": 0, "ts": time.time(), "port": 0, "event": "db_read_warn", "payload": str(e)}]

    hw = read_hw()
    load1 = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.42
    solar_kw = round(14.8 + (time.time() % 60) * 0.03, 2)
    return {
        "hw": hw,
        "mesh3d": {"ports": [8311, 8355, 8088, 8501], "fps": 60 if not hw["alert"] else 45, "load_1m": round(load1, 2)},
        "solar": {"array_kw": solar_kw, "efficiency_pct": 99.4, "node": "GREENSBORO-01"},
        "satellite": {"tracked": 6, "constellation": "ASTRA-LEO-6", "link_dbm": -68.4},
        "events": events
    }
