import os, math, time, hashlib, sqlite3

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")

def get_naval_laser_frame():
    now = time.time()
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    aesa_scan_hz = round(42.0 + 6.5 * abs(math.sin(now * 0.4)), 1)
    hel_kw = round(148.5 + 11.2 * abs(math.cos(now * 0.3)), 1)
    mach_vel = round(6.8 + 1.4 * abs(math.sin(now * 0.25)), 2)
    solar_flux_wm2 = round(1361.2 + 1.8 * math.cos(now * 0.2), 2)
    wifi7_gbps = round(5.42 + 0.38 * abs(math.sin(now * 0.5)), 2)
    bandwidth_credit = round((solar_flux_wm2 * wifi7_gbps) / 1000.0, 4)
    proof_hash = hashlib.sha256(f"{ts}:{hel_kw}:{mach_vel}:{wifi7_gbps}".encode()).hexdigest()[:14].upper()

    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        con.execute("""
            CREATE TABLE IF NOT EXISTS v458_naval_broadband_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT, aesa_hz REAL, hel_kw REAL, mach_vel REAL,
                solar_wm2 REAL, wifi7_gbps REAL, bw_credit REAL
            )
        """)
        con.execute(
            "INSERT INTO v458_naval_broadband_log (ts, aesa_hz, hel_kw, mach_vel, solar_wm2, wifi7_gbps, bw_credit) VALUES (?,?,?,?,?,?,?)",
            (ts, aesa_scan_hz, hel_kw, mach_vel, solar_flux_wm2, wifi7_gbps, bandwidth_credit)
        )
        con.execute("DELETE FROM v458_naval_broadband_log WHERE id NOT IN (SELECT id FROM v458_naval_broadband_log ORDER BY id DESC LIMIT 80)")
        con.commit()
        con.close()
    except Exception:
        pass

    return {
        "version": "v458-NAVAL-HEL-WIFI7",
        "ts": ts,
        "aesa_radar": {"band": "S/X-Band Dual-AESA", "scan_hz": aesa_scan_hz, "tracks": 128},
        "laser_hel": {"output_kw": hel_kw, "beam_lock": "ADAPTIVE-OPTICS-LOCKED", "atmos_trans_pct": 94.6},
        "hypersonic_solar": {"mach": mach_vel, "solar_irradiance_wm2": solar_flux_wm2},
        "wifi7_broadband": {"channel": "6GHz-320MHz-MLO", "throughput_gbps": wifi7_gbps, "solar_bw_credits": bandwidth_credit},
        "proof_sha": proof_hash
    }
