import math, time
from isaac_sim_bridge_v167 import step_isaac_sim

TWIST_MEM = {"vx": 0.55, "vy": 0.0, "az": 0.22, "updated": 0.0}

def update_and_get_trajectory(vx=None, vy=None, az=None):
    if vx is not None:
        TWIST_MEM["vx"] = max(-2.0, min(2.0, float(vx)))
        TWIST_MEM["updated"] = time.time()
    if vy is not None:
        TWIST_MEM["vy"] = max(-2.0, min(2.0, float(vy)))
    if az is not None:
        TWIST_MEM["az"] = max(-2.0, min(2.0, float(az)))

    sim = step_isaac_sim()
    t = time.time()
    # Gentle autonomous figure-eight sweep when no manual Twist was sent in last 15s
    if t - TWIST_MEM["updated"] > 15.0:
        vx_now = round(0.48 + 0.22 * math.cos(t * 0.7), 3)
        az_now = round(0.32 * math.sin(t * 0.5), 3)
    else:
        vx_now = TWIST_MEM["vx"]
        az_now = TWIST_MEM["az"]

    return dict(
        version="v173",
        vx=vx_now,
        vy=TWIST_MEM["vy"],
        az=az_now,
        contact_force_n=sim.get("contact_force_n", 150.0),
        torso_yaw=sim.get("joints", {}).get("torso_yaw", 0.0),
        stage_prim=sim.get("stage_prim", "/World/UNITREE_G1")
    )
