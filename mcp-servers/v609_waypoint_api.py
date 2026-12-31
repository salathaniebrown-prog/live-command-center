import json, time
from pathlib import Path

WP_FILE = Path.home() / "projects" / "GIT-BASH" / "backups" / "v609_amr_waypoint.json"

def set_amr_waypoint(x, z, label="FLOOR_TARGET"):
    data = {
        "x": round(max(-5.5, min(5.5, float(x))), 2),
        "z": round(max(-16.0, min(10.0, float(z))), 2),
        "label": str(label)[:40],
        "ts": int(time.time())
    }
    WP_FILE.parent.mkdir(parents=True, exist_ok=True)
    WP_FILE.write_text(json.dumps(data))
    return data

def get_amr_waypoint():
    if WP_FILE.exists():
        try:
            return json.loads(WP_FILE.read_text())
        except Exception:
            pass
    return {"x": 0.0, "z": 2.0, "label": "AISLE_HOME", "ts": 0}
