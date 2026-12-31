from astra_shm_bus import write_shm_pose, read_shm_pose
import urllib.parse
import socket

def get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "localhost"
    finally:
        s.close()
    return ip

import math, json, time, sqlite3, urllib.request

DB_PATH = "astra_v343_worlds.db"

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def solve_unitree_ik(lx, ly, lz, rx, ry, rz, grip=0.0):
    # Map Meta Quest 3 Touch Plus controller poses (meters relative to HMD) -> Unitree H1/G1 7-DoF arm angles (rad)
    l_sh_pitch = round(clamp(-math.atan2(ly, max(0.15, -lz)), -1.8, 1.8), 3)
    l_sh_roll  = round(clamp((lx + 0.22) * 2.1, -0.4, 2.2), 3)
    l_elbow    = round(clamp(1.55 - math.hypot(lx + 0.22, ly, lz) * 2.4, 0.0, 2.3), 3)

    r_sh_pitch = round(clamp(-math.atan2(ry, max(0.15, -rz)), -1.8, 1.8), 3)
    r_sh_roll  = round(clamp((rx - 0.22) * 2.1, -2.2, 0.4), 3)
    r_elbow    = round(clamp(1.55 - math.hypot(rx - 0.22, ry, rz) * 2.4, 0.0, 2.3), 3)

    gripper_pct = round(clamp(grip * 100.0, 0.0, 100.0), 1)
    return {
        "left_arm_rad": [l_sh_pitch, l_sh_roll, 0.0, l_elbow, 0.0, 0.0, 0.0],
        "right_arm_rad": [r_sh_pitch, r_sh_roll, 0.0, r_elbow, 0.0, 0.0, 0.0],
        "dex3_grip_pct": gripper_pct,
    }

def step_teleop(lx=None, ly=None, lz=None, rx=None, ry=None, rz=None, grip=0.5, mode="SIM"):
    t = time.time()
    if lx is None:
        lx, ly, lz = round(-0.26 + 0.08 * math.sin(t), 3), round(-0.12 + 0.14 * math.cos(t * 1.3), 3), -0.38
        rx, ry, rz = round(0.26 + 0.08 * math.cos(t), 3), round(-0.10 + 0.14 * math.sin(t * 1.3), 3), -0.36
        grip = round(0.5 + 0.5 * math.sin(t * 2.0), 2)

    ik = solve_unitree_ik(float(lx), float(ly), float(lz), float(rx), float(ry), float(rz), float(grip))
    cur_shm = read_shm_pose()
    gd_mode = (cur_shm["gd01_mode"] + 1) % 3 if float(grip) > 0.78 else cur_shm["gd01_mode"]
    shm_seq = write_shm_pose(lx, ly, lz, rx, ry, rz, grip, gd_mode)

    # Forward IK joint frame to :8310 git_bash_mcp.py JSON-RPC 2.0
    rpc_ack = "LOCAL_WAL"
    try:
        payload = json.dumps({"jsonrpc": "2.0", "id": 435, "method": "ros2.teleop_ik", "params": {"robot": "unitree_h1_g1", "mode": mode, "ik": ik}}).encode("utf-8")
        req = urllib.request.Request("http://localhost:8310/jsonrpc", data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=0.25) as r:
            if r.getcode() == 200:
                rpc_ack = "ROS2:8310_SYNCED"
    except Exception:
        pass

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("CREATE TABLE IF NOT EXISTS quest3_unitree_teleop (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, mode TEXT, ik_json TEXT, rpc_ack TEXT);")
    cur = con.execute("INSERT INTO quest3_unitree_teleop (ts, mode, ik_json, rpc_ack) VALUES (?, ?, ?, ?);", (t, mode, json.dumps(ik), rpc_ack))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    lan_ip = get_lan_ip()
    try:
        q_ik = urllib.parse.quote(json.dumps(ik))
        urllib.request.urlopen(f"http://localhost:8321/?unitree_ik={q_ik}", timeout=0.15)
    except Exception:
        pass
    return {"ok": True, "wal_id": wal_id, "mode": mode, "rpc": rpc_ack, "lan_url": f"http://{lan_ip}:8355/?v=438", "shm_seq": shm_seq, "gd01_mode": gd_mode, "ik": ik}
