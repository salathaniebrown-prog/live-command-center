import math, time
from trajectory_v173 import TWIST_MEM

def get_depth_obstacles_and_replan():
    t = time.time()
    # Dynamic obstacle drifting across forward RGB-D frustum
    obs_x = round(0.55 * math.sin(t * 0.65), 3)
    obs_z = round(1.15 + 0.55 * math.cos(t * 0.45), 3)
    dist = round(math.hypot(obs_x, obs_z), 3)

    points = []
    for i in range(48):
        ang = (i / 48.0) * math.tau
        rad = 0.14 + 0.05 * math.sin(i * 3.0 + t)
        px = round(obs_x + rad * math.cos(ang), 3)
        py = round(-0.25 + ((i % 8) - 4) * 0.08, 3)
        pz = round(obs_z + rad * math.sin(ang), 3)
        points.append([px, py, pz])

    avoid_active = dist < 0.92 and abs(obs_x) < 0.45
    if avoid_active:
        steer = 0.58 if obs_x < 0 else -0.58
        TWIST_MEM["vx"] = 0.22
        TWIST_MEM["az"] = steer
        TWIST_MEM["updated"] = t

    return dict(
        version="v176",
        obstacle_dist_m=dist,
        obstacle_center=[obs_x, -0.25, obs_z],
        avoidance_active=avoid_active,
        replanned_vx=TWIST_MEM["vx"],
        replanned_az=TWIST_MEM["az"],
        point_count=len(points),
        points=points
    )
