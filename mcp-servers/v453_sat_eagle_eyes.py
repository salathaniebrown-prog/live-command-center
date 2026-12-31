import os, math, time, json, sqlite3

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")

CONSTELLATION = (
    ("ISS-ZARYA", "LEO-408KM", "145.80 MHz / S-Band", 51.6, 5400.0, 0.0),
    ("STARLINK-31420", "LEO-550KM", "19.7 GHz Ka-Band", 53.0, 5760.0, 1.1),
    ("NOAA-20-JPSS", "SSO-824KM", "7.81 GHz X-Band", 98.7, 6080.0, 2.2),
    ("GOES-19-EAST", "GEO-35786KM", "16.8 GHz Ka-Band", 0.0, 86400.0, 3.3),
    ("PSYCHE-DSOC", "DEEP-SPACE", "8.42 GHz DSN-Ka", 12.4, 14400.0, 4.4),
    ("JWST-L2-RELAY", "L2-1.5MKM", "25.9 GHz Ka-Band", 5.2, 21600.0, 5.5),
)

_LAST_LOG_TS = 0.0

def get_eagle_eyes_frame(lock_id=""):
    global _LAST_LOG_TS
    now = time.time()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    sweep_deg = round((now * 48.0) % 360.0, 1)
    sats = []
    locked_sat = None

    for sat_id, orbit, band, inc, period, phase_off in CONSTELLATION:
        ang = ((now % period) / period) * 2.0 * math.pi + phase_off
        az = round((math.degrees(ang) + 360.0) % 360.0, 1)
        if orbit.startswith("GEO") or orbit.startswith("L2"):
            el = round(44.2 + 3.5 * math.sin(ang), 1)
            slant_km = 37420.0 if orbit.startswith("GEO") else 1500000.0
        else:
            el = round(max(4.0, 76.0 * abs(math.sin(ang))), 1)
            alt = 408.0 if "408" in orbit else (550.0 if "550" in orbit else 824.0)
            slant_km = round(alt / max(0.18, math.sin(math.radians(el))), 1)

        snr_db = round(15.4 + 8.6 * (el / 90.0), 1)
        status = "AOS-LOCKED" if el >= 15.0 else "HORIZON-ACQ"
        item = {
            "id": sat_id,
            "orbit": orbit,
            "band": band,
            "az_deg": az,
            "el_deg": el,
            "slant_km": slant_km,
            "snr_db": snr_db,
            "status": status
        }
        sats.append(item)
        if lock_id and sat_id == lock_id:
            locked_sat = item

    if not locked_sat:
        locked_sat = max(sats, key=lambda x: x["el_deg"])

    if (now - _LAST_LOG_TS) >= 30.0:
        _LAST_LOG_TS = now
        try:
            con = sqlite3.connect(DB_PATH, timeout=5)
            con.execute("""
                CREATE TABLE IF NOT EXISTS v453_satellite_passes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT,
                    sat_id TEXT,
                    orbit TEXT,
                    az_deg REAL,
                    el_deg REAL,
                    snr_db REAL,
                    status TEXT
                )
            """)
            con.execute(
                "INSERT INTO v453_satellite_passes (ts, sat_id, orbit, az_deg, el_deg, snr_db, status) VALUES (?,?,?,?,?,?,?)",
                (ts, locked_sat["id"], locked_sat["orbit"], locked_sat["az_deg"], locked_sat["el_deg"], locked_sat["snr_db"], locked_sat["status"])
            )
            con.execute("DELETE FROM v453_satellite_passes WHERE id NOT IN (SELECT id FROM v453_satellite_passes ORDER BY id DESC LIMIT 100)")
            con.commit()
            con.close()
        except Exception:
            pass

    return {
        "version": "v453-EAGLE-EYES",
        "node": "GREENSBORO-NODE-01 (36.07N, 79.79W)",
        "ts": ts,
        "radar_sweep_deg": sweep_deg,
        "active_lock": locked_sat,
        "satellites": sats
    }
