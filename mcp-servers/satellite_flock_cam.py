import json, math, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
FLOCK_STATE = BASE / "flock_camera_sync.json"
SAT_FILE = BASE / "sat_proof_pulse.json"
DRONE_FILE = BASE / "ai_drone_swarm_telemetry.json"
OUTBOX = Path.home() / "alstra-workspace/alstra_council_outbox.json"

DEFAULT_FLOCK = {
    "mode": "SAT_FLOCK_LOCK",
    "target": "ISS_NADIR",
    "car_index": 0,
    "yaw": 0.4,
    "pitch": 0.35,
    "zoom": 5.4,
    "gsd_m_px": 0.32,
    "locked": True,
}

def compute_flock_state(patch: dict = None) -> dict:
    cur = dict(DEFAULT_FLOCK)
    if FLOCK_STATE.exists():
        try:
            cur.update(json.loads(FLOCK_STATE.read_text(errors="ignore")))
        except Exception:
            pass
    if patch:
        for k in ("mode", "target", "car_index", "yaw", "pitch", "zoom", "locked"):
            if k in patch and patch[k] is not None:
                cur[k] = patch[k]

    sat = json.loads(SAT_FILE.read_text(errors="ignore")) if SAT_FILE.exists() else {}
    iss_list = sat.get("constellations", {}).get("iss_live", {}).get("sample", [])
    iss = iss_list[0] if iss_list else {"lat": 36.0726, "lon": -79.7920, "alt_km": 420.0}

    uav_data = json.loads(DRONE_FILE.read_text(errors="ignore")) if DRONE_FILE.exists() else {}
    cars = uav_data.get("drones", [])

    if cur["mode"] == "CAR_POV" and cars:
        idx = int(cur.get("car_index", 0)) % len(cars)
        car = cars[idx]
        c_lon = math.radians(float(car.get("lon", -79.7920)))
        c_lat = math.radians(float(car.get("lat", 36.0726)))
        hdg_rad = math.radians(float(car.get("heading_deg", 0.0)))
        cur["yaw"] = round(-c_lon - math.pi / 2.0 + math.sin(hdg_rad) * 0.22, 4)
        cur["pitch"] = round(max(-1.1, min(1.1, c_lat * 0.85 + 0.14)), 4)
        cur["zoom"] = 4.55
        cur["active_car_id"] = car.get("id", "GSO-AERO-CAR-01")
    elif cur["mode"] == "SAT_FLOCK_LOCK" and cur["target"] == "ISS_NADIR":
        i_lon = math.radians(float(iss.get("lon", -79.7920)))
        i_lat = math.radians(float(iss.get("lat", 36.0726)))
        cur["yaw"] = round(-i_lon - math.pi / 2.0, 4)
        cur["pitch"] = round(max(-1.1, min(1.1, i_lat * 0.85)), 4)
        cur["zoom"] = round(max(4.6, min(9.5, float(cur.get("zoom", 5.4)))), 3)
    elif cur["mode"] == "SAT_FLOCK_LOCK" and cur["target"] == "GREENSBORO_NADIR":
        cur["yaw"] = round(-math.radians(-79.7920) - math.pi / 2.0, 4)
        cur["pitch"] = round(math.radians(36.0726) * 0.85, 4)
        cur["zoom"] = round(max(4.6, min(9.5, float(cur.get("zoom", 5.2)))), 3)

    cur["gsd_m_px"] = round(max(0.08, (float(cur["zoom"]) - 4.0) * 0.24), 3)
    cur["epoch"] = int(time.time())
    cur["alstra_outbox_active"] = OUTBOX.exists()
    FLOCK_STATE.write_text(json.dumps(cur, indent=2) + "\n")
    return cur

if __name__ == "__main__":
    print(json.dumps(compute_flock_state(), indent=2))
