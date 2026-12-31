import time, math, json
from pathlib import Path

STATE_FILE = Path.home() / "projects" / "GIT-BASH" / "backups" / "v608_fleet_mode.json"
MODES = ("PATROL_AISLE", "INSPECT_RDS_POD", "E_STOP_HOLD")

def get_fleet_mode():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text()).get("mode", "PATROL_AISLE")
        except Exception:
            pass
    return "PATROL_AISLE"

def cycle_fleet_mode():
    cur = get_fleet_mode()
    nxt = MODES[(MODES.index(cur) + 1) % len(MODES)] if cur in MODES else "PATROL_AISLE"
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({"mode": nxt}))
    return nxt

def compute_wam_kinematics(cycle=False):
    mode = cycle_fleet_mode() if cycle else get_fleet_mode()
    t = time.time()
    if mode == "E_STOP_HOLD":
        v_mps, omega, z_pos, x_pos = 0.0, 0.0, 1.5, 0.0
    elif mode == "INSPECT_RDS_POD":
        v_mps = round(0.45 + 0.12 * math.sin(t * 1.4), 2)
        omega = round(0.18 * math.cos(t * 1.1), 3)
        z_pos = round(-1.2 + math.sin(t * 0.6) * 2.8, 2)
        x_pos = round(1.15 + math.cos(t * 0.6) * 0.25, 2)
    else:
        v_mps = round(1.35 + 0.25 * math.sin(t * 0.8), 2)
        omega = round(0.22 * math.cos(t * 0.7), 3)
        z_pos = round(math.sin(t * 0.35) * 9.5, 2)
        x_pos = round(math.sin(t * 0.7) * 0.55, 2)

    gmsl_gbps = round(8 * 1.48 if mode != "E_STOP_HOLD" else 2.96, 2)
    return {
        "fleet_mode": mode,
        "amr_pose": {"x": x_pos, "z": z_pos, "v_mps": v_mps, "omega": omega},
        "gmsl3_throughput_gbps": gmsl_gbps,
        "horizon_sec": 1.5
    }
