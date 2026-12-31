import json
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
ORBIT_FILE = BASE / "orbit_camera_state.json"
DEFAULT_CAM = {"yaw": 0.4, "pitch": 0.35, "zoom": 11.0, "locked": False}

def load_orbit() -> dict:
    if ORBIT_FILE.exists():
        try:
            d = json.loads(ORBIT_FILE.read_text(errors="ignore"))
            return {
                "yaw": float(d.get("yaw", 0.4)),
                "pitch": float(d.get("pitch", 0.35)),
                "zoom": float(d.get("zoom", 11.0)),
                "locked": bool(d.get("locked", False)),
            }
        except Exception:
            pass
    ORBIT_FILE.write_text(json.dumps(DEFAULT_CAM, indent=2) + "\n")
    return dict(DEFAULT_CAM)

def save_orbit(req: dict) -> dict:
    cur = load_orbit()
    cur["yaw"] = round(float(req.get("yaw", cur["yaw"])), 4)
    cur["pitch"] = round(max(-1.2, min(1.2, float(req.get("pitch", cur["pitch"])))), 4)
    cur["zoom"] = round(max(4.5, min(24.0, float(req.get("zoom", cur["zoom"])))), 3)
    cur["locked"] = bool(req.get("locked", cur["locked"]))
    ORBIT_FILE.write_text(json.dumps(cur, indent=2) + "\n")
    return {"ok": True, "orbit": cur}
