import json, math, time, urllib.request
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
SAT_FILE = BASE / "sat_proof_pulse.json"
PASS_TABLE_FILE = BASE / "greensboro_24h_passes.json"
GS_LAT = 36.0726
GS_LON = -79.7920
GS_ALT_KM = 0.272
RE_KM = 6371.0

def _ecef(lat_deg: float, lon_deg: float, alt_km: float):
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    r = RE_KM + alt_km
    return (
        r * math.cos(lat) * math.cos(lon),
        r * math.cos(lat) * math.sin(lon),
        r * math.sin(lat),
    )

def _az_el_range(s_lat: float, s_lon: float, s_alt: float):
    gx, gy, gz = _ecef(GS_LAT, GS_LON, GS_ALT_KM)
    sx, sy, sz = _ecef(s_lat, s_lon, s_alt)
    dx, dy, dz = sx - gx, sy - gy, sz - gz
    slant_km = math.sqrt(dx*dx + dy*dy + dz*dz)
    lat, lon = math.radians(GS_LAT), math.radians(GS_LON)
    e = -math.sin(lon)*dx + math.cos(lon)*dy
    n = -math.sin(lat)*math.cos(lon)*dx - math.sin(lat)*math.sin(lon)*dy + math.cos(lat)*dz
    u = math.cos(lat)*math.cos(lon)*dx + math.cos(lat)*math.sin(lon)*dy + math.sin(lat)*dz
    el_deg = math.degrees(math.asin(max(-1.0, min(1.0, u / max(1e-6, slant_km)))))
    az_deg = (math.degrees(math.atan2(e, n)) + 360.0) % 360.0
    return round(az_deg, 2), round(el_deg, 2), round(slant_km, 1)

def predict_24h_passes(s_lat: float, s_lon: float, s_alt: float) -> list:
    # Propagate 24h orbital ground track (92.9m ISS / ~101m NOAA sun-sync) in 2-min steps
    now = int(time.time())
    targets = [
        {"name": "ISS (NORAD 25544)", "inc": 51.64, "period_s": 5574.0, "alt_km": s_alt or 420.0, "lat0": s_lat, "lon0": s_lon},
        {"name": "NOAA-19 (NORAD 33591)", "inc": 98.7, "period_s": 6114.0, "alt_km": 850.0, "lat0": 12.0, "lon0": -76.0},
        {"name": "NOAA-20 (NORAD 43013)", "inc": 98.7, "period_s": 6084.0, "alt_km": 824.0, "lat0": -18.0, "lon0": -82.0},
    ]
    schedule = []
    for tgt in targets:
        inc_r = math.radians(tgt["inc"])
        phase0 = math.asin(max(-1.0, min(1.0, math.sin(math.radians(tgt["lat0"])) / max(0.01, math.sin(inc_r)))))
        lon0 = tgt["lon0"]
        in_pass = False
        cur_pass = {}
        for step in range(0, 86400, 120):
            t = now + step
            ang = phase0 + (2.0 * math.pi * step / tgt["period_s"])
            lat = math.degrees(math.asin(math.sin(inc_r) * math.sin(ang)))
            lon = ((lon0 + (360.0 * step / tgt["period_s"]) - (360.0 * step / 86164.0) + 180.0) % 360.0) - 180.0
            az, el, rng = _az_el_range(lat, lon, tgt["alt_km"])
            if el >= 10.0 and not in_pass:
                in_pass = True
                cur_pass = {"satellite": tgt["name"], "aos_epoch": t, "aos_utc": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t)), "aos_az": az, "max_el": el, "max_az": az, "min_range_km": rng}
            elif el >= 10.0 and in_pass:
                if el > cur_pass["max_el"]:
                    cur_pass["max_el"] = el
                    cur_pass["max_az"] = az
                    cur_pass["min_range_km"] = rng
            elif el < 10.0 and in_pass:
                in_pass = False
                cur_pass["los_epoch"] = t
                cur_pass["los_utc"] = time.strftime("%H:%M UTC", time.gmtime(t))
                cur_pass["duration_s"] = t - cur_pass["aos_epoch"]
                schedule.append(cur_pass)
    schedule.sort(key=lambda x: x["aos_epoch"])
    PASS_TABLE_FILE.write_text(json.dumps({"station": "Greensboro-NC", "generated_epoch": now, "passes_24h": schedule[:18]}, indent=2) + "\n")
    return schedule[:18]

def compute_greensboro_los() -> dict:
    s_lat, s_lon, s_alt = 0.0, 0.0, 420.0
    if SAT_FILE.exists():
        sat = json.loads(SAT_FILE.read_text(errors="ignore"))
        iss_list = sat.get("constellations", {}).get("iss_live", {}).get("sample", [])
        if iss_list:
            iss = iss_list[0]
            s_lat, s_lon, s_alt = float(iss.get("lat", 0.0)), float(iss.get("lon", 0.0)), float(iss.get("alt_km", 420.0))
    az_deg, el_deg, slant_km = _az_el_range(s_lat, s_lon, s_alt)
    passes = predict_24h_passes(s_lat, s_lon, s_alt)
    return {
        "station": "Greensboro-NC (36.07N,-79.79W)",
        "target": "ISS (NORAD 25544)",
        "epoch": int(time.time()),
        "iss_lat": round(s_lat, 4),
        "iss_lon": round(s_lon, 4),
        "iss_alt_km": round(s_alt, 2),
        "azimuth_deg": az_deg,
        "elevation_deg": el_deg,
        "slant_range_km": slant_km,
        "visible": el_deg > 0.0,
        "acquired": el_deg >= 10.0,
        "next_passes_24h": passes[:6],
    }

if __name__ == "__main__":
    print(json.dumps(compute_greensboro_los(), indent=2))
