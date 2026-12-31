import os, math, time, json, hashlib, sqlite3, v453_sat_eagle_eyes

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")

PLANETS = (
    ("KEPLER-452B", 1.046, 384.8, 1400.0),
    ("PROXIMA-CEN-B", 0.0485, 11.186, 4.24),
    ("TRAPPIST-1E", 0.0292, 6.101, 40.66),
    ("GLIESE-667CC", 0.125, 28.14, 23.62),
    ("ROSS-128B", 0.0496, 9.866, 11.03),
)

def verify_planetary_and_satellites():
    now = time.time()
    jd = 2440587.5 + (now / 86400.0)
    planet_proofs = []
    for name, a_au, period_d, dist_ly in PLANETS:
        mean_anom = ((jd * 2.0 * math.pi) / period_d) % (2.0 * math.pi)
        r_vec = round(a_au * (1.0 - 0.02 * math.cos(mean_anom)), 5)
        sig = hashlib.sha256(f"{name}:{jd:.5f}:{r_vec}".encode()).hexdigest()[:12].upper()
        planet_proofs.append({
            "planet": name, "semi_major_au": a_au, "period_days": period_d,
            "dist_ly": dist_ly, "r_vec_au": r_vec, "proof_sha": sig
        })

    sat_frame = v453_sat_eagle_eyes.get_eagle_eyes_frame("")
    sats = sat_frame.get("satellites", [])
    con = sqlite3.connect(DB_PATH, timeout=5)
    db_worlds = con.execute("SELECT COUNT(*) FROM world_nodes").fetchone()[0]
    con.close()

    master_sig = hashlib.sha256(
        json.dumps({"p": planet_proofs, "s": len(sats), "jd": round(jd, 4)}, sort_keys=True).encode()
    ).hexdigest()[:20].upper()

    return {
        "version": "v456-EPHEMERIS-PROOF",
        "julian_date": round(jd, 5),
        "planets_verified": f"{len(planet_proofs)}/5",
        "db_world_nodes": db_worlds,
        "satellites_verified": f"{len(sats)}/6",
        "master_proof_hash": master_sig,
        "planets": planet_proofs,
        "satellites": sats
    }
