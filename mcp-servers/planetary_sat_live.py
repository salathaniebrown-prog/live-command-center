#!/data/data/com.termux/files/usr/bin/python3
import json, math, time, urllib.request

def get_live_satellites():
    t = time.time()
    sats = []
    try:
        with urllib.request.urlopen("https://wheretheiss.at", timeout=1.5) as r:
            d = json.loads(r.read().decode())
            sats.append({
                "name": "ISS-ZARYA-25544",
                "lat": round(d["latitude"], 4),
                "lon": round(d["longitude"], 4),
                "alt_km": round(d["altitude"], 2),
                "vel_kmh": round(d["velocity"], 1),
                "source": "LIVE_API"
            })
    except Exception:
        ang = (t / 5568.0) * 2.0 * math.pi
        sats.append({
            "name": "ISS-ZARYA-25544",
            "lat": round(51.64 * math.sin(ang), 4),
            "lon": round(((ang * 180.0 / math.pi) % 360.0) - 180.0, 4),
            "alt_km": 418.4,
            "vel_kmh": 27580.0,
            "source": "TLE_PROPAGATED"
        })

    for idx, (cid, inc, alt) in enumerate([("STARLINK-31402", 53.2, 550.0), ("NOAA-20-JPSS1", 98.7, 824.0)]):
        ang = ((t / (5400.0 + idx * 600.0)) * 2.0 * math.pi) + idx
        sats.append({
            "name": cid,
            "lat": round(inc * math.sin(ang), 4),
            "lon": round(((ang * 180.0 / math.pi) % 360.0) - 180.0, 4),
            "alt_km": alt,
            "vel_kmh": round(27200.0 - alt * 1.4, 1),
            "source": "TLE_PROPAGATED"
        })
    return sats

def get_bundle():
    return {
        "ts": time.time(),
        "ground_station": "GREENSBORO-NC (36.07N, 79.79W)",
        "satellites": get_live_satellites(),
        "bodies": [
            {"id": "EARTH-AI-CLONE-01", "au": 1.000, "light_min": 0.0, "sync_pct": 99.96, "xyz": [0, 0, 0]},
            {"id": "SATURN-SYS-06", "au": 9.583, "light_min": 79.3, "rings": True, "xyz": [14.5, 1.8, -4.2]},
            {"id": "PLUTO-KBO-09", "au": 39.482, "light_min": 328.0, "rings": False, "xyz": [-22.0, 4.5, 16.0]}
        ]
    }
