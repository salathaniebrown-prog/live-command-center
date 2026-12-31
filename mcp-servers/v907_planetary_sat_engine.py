import json, math, os, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_datalab.db")
GROUND_STATION = {"id": "GREENSBORO-KA-01", "lat": 36.0726, "lon": -79.7920, "freq_ghz": 19.7}

EXOPLANETS = [
    {"name": "Kepler-452b", "period_days": 384.84, "dist_ly": 1402.0, "eq_temp_k": 265, "transit_depth_ppm": 200},
    {"name": "TRAPPIST-1e", "period_days": 6.10, "dist_ly": 40.7, "eq_temp_k": 251, "transit_depth_ppm": 4800},
    {"name": "Proxima Centauri b", "period_days": 11.19, "dist_ly": 4.24, "eq_temp_k": 234, "transit_depth_ppm": 520},
]

SATELLITES = [
    {"norad": "AEGIS-ORBIT-3", "alt_km": 550.0, "inc_deg": 53.2, "vel_kms": 7.61, "mod": "QPSK-LOCK"},
    {"norad": "STARLINK-GSO-1", "alt_km": 547.5, "inc_deg": 53.0, "vel_kms": 7.59, "mod": "KA-BEAM-19.7"},
    {"norad": "TESS-EXO-RELAY", "alt_km": 108000.0, "inc_deg": 37.0, "vel_kms": 2.14, "mod": "DSN-OPTICAL"},
]

def init_db():
    c = sqlite3.connect(DB_PATH)
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("""
        CREATE TABLE IF NOT EXISTS planetary_sat_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL,
            ground_station TEXT,
            doppler_khz REAL,
            active_sat TEXT,
            exoplanet_target TEXT,
            flux_norm REAL
        )
    """)
    c.commit()
    c.close()

def compute_frame():
    now = time.time()
    phase = (now % 90.0) / 90.0 * 2.0 * math.pi
    elev_deg = round(max(5.0, 78.0 * abs(math.sin(phase))), 2)
    radial_vel = 7.61 * math.cos(phase) * math.cos(math.radians(elev_deg))
    doppler_khz = round((radial_vel / 299792.458) * (GROUND_STATION["freq_ghz"] * 1e6), 3)

    planets = []
    for i, p in enumerate(EXOPLANETS):
        orb_phase = ((now / 86400.0) / p["period_days"] + i * 0.33) % 1.0
        in_transit = orb_phase < 0.04
        dip = (p["transit_depth_ppm"] / 1e6) * math.sin((orb_phase / 0.04) * math.pi) if in_transit else 0.0
        planets.append({
            **p,
            "orbital_phase": round(orb_phase, 5),
            "in_transit": in_transit,
            "normalized_flux": round(1.0 - dip, 6),
        })

    sats = []
    for j, s in enumerate(SATELLITES):
        ang = (now * 0.08 + j * 2.094) % (2.0 * math.pi)
        sats.append({
            **s,
            "sub_lat": round(s["inc_deg"] * math.sin(ang), 4),
            "sub_lon": round(((ang * 180.0 / math.pi) - 180.0), 4),
            "snr_db": round(18.4 + 3.2 * math.cos(ang), 2),
        })

    frame = {
        "version": "v907-planetary-sat",
        "ts": now,
        "ground_station": {**GROUND_STATION, "elevation_deg": elev_deg, "doppler_shift_khz": doppler_khz, "link": "PHASE-LOCKED"},
        "satellites": sats,
        "exoplanets": planets,
    }

    try:
        c = sqlite3.connect(DB_PATH)
        c.execute(
            "INSERT INTO planetary_sat_telemetry (ts, ground_station, doppler_khz, active_sat, exoplanet_target, flux_norm) VALUES (?,?,?,?,?,?)",
            (now, GROUND_STATION["id"], doppler_khz, sats[0]["norad"], planets[0]["name"], planets[0]["normalized_flux"]),
        )
        c.commit()
        c.close()
    except Exception:
        pass
    return frame

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        payload = json.dumps(compute_frame(), indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        return

if __name__ == "__main__":
    init_db()
    srv = ThreadingHTTPServer(("127.0.0.1", 8366), Handler)
    print("v907 Planetary Satellite Telemetry online on 127.0.0.1:8366")
    srv.serve_forever()
