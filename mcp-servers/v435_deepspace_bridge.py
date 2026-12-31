import os, math, time, json, sqlite3

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")
PASS_JSON = os.path.expanduser("~/projects/GIT-BASH/mcp-servers/greensboro_24h_passes.json")

# Greensboro Node-01 coordinates
LAT_GSO = 36.0726
LON_GSO = -79.7920

DSN_COMPLEXES = (
    ("DSS-24 GOLDSTONE", 35.4267, -116.8900, "8.42 GHz X/Ka-Band", "PSYCHE / DSOC-LASER"),
    ("DSS-34 CANBERRA", -35.4014, 148.9817, "8.40 GHz X-Band", "VOYAGER-1 / MRO"),
    ("DSS-54 MADRID", 40.4314, -4.2481, "32.0 GHz Ka-Band", "JWST / EUROPA-CLIPPER"),
)

def init_db():
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("""
        CREATE TABLE IF NOT EXISTS v435_deepspace_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            dsn_station TEXT,
            target_craft TEXT,
            band TEXT,
            gso_az_deg REAL,
            gso_el_deg REAL,
            doppler_khz REAL,
            snr_db REAL,
            dtn_bundles_queued INTEGER
        )
    """)
    con.commit()
    con.close()

def compute_frame():
    now = time.time()
    # Orbital phase simulation anchored to UTC epoch for continuous smooth progression
    phase = (now % 5400.0) / 5400.0 * 2.0 * math.pi
    idx = int((now // 300) % len(DSN_COMPLEXES))
    station, _, _, band, craft = DSN_COMPLEXES[idx]

    az = round((math.degrees(phase) + 180.0) % 360.0, 2)
    el = round(max(5.0, 68.5 * abs(math.sin(phase))), 2)
    # Radial velocity component (km/s) -> Ka-band (19.7 GHz) Doppler shift in kHz
    v_rad = 7.45 * math.cos(phase)
    doppler_khz = round((v_rad / 299792.458) * 19700000.0, 3)
    snr_db = round(14.2 + 6.8 * math.sin(phase * 0.5), 2)
    dtn_bundles = int(12 + (now % 37))
    return station, craft, band, az, el, doppler_khz, snr_db, dtn_bundles

def run_loop():
    init_db()
    while True:
        try:
            station, craft, band, az, el, doppler, snr, bundles = compute_frame()
            ts = time.strftime("%Y-%m-%d %H:%M:%S")
            con = sqlite3.connect(DB_PATH, timeout=5)
            con.execute(
                "INSERT INTO v435_deepspace_telemetry (ts, dsn_station, target_craft, band, gso_az_deg, gso_el_deg, doppler_khz, snr_db, dtn_bundles_queued) VALUES (?,?,?,?,?,?,?,?,?)",
                (ts, station, craft, band, az, el, doppler, snr, bundles)
            )
            con.execute("DELETE FROM v435_deepspace_telemetry WHERE id NOT IN (SELECT id FROM v435_deepspace_telemetry ORDER BY id DESC LIMIT 120)")
            con.commit()
            con.close()

            with open(PASS_JSON, "w", encoding="utf-8") as f:
                json.dump({
                    "node": "GREENSBORO-NODE-01",
                    "lat": LAT_GSO,
                    "lon": LON_GSO,
                    "ts": ts,
                    "active_dsn": station,
                    "target": craft,
                    "band": band,
                    "azimuth_deg": az,
                    "elevation_deg": el,
                    "ka_doppler_khz": doppler,
                    "snr_db": snr,
                    "dtn_bundles": bundles
                }, f, indent=2)
        except Exception:
            pass
        time.sleep(5)

if __name__ == "__main__":
    run_loop()
