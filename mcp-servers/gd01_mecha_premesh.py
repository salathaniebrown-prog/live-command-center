from astra_shm_bus import write_shm_pose, read_shm_pose
import math, json, time, sqlite3, hashlib

DB_PATH = "astra_v343_worlds.db"

MODES = ("BIPEDAL_MECHA", "HYBRID_GUARDIAN", "AEROSPACE_JET")

def step_gd01(mode_idx=0):
    t = time.time()
    m_idx = int(mode_idx) % len(MODES)
    s = read_shm_pose()
    shm_seq = write_shm_pose(s.get('lx',-0.25), s.get('ly',-0.1), s.get('lz',-0.35), s.get('rx',0.25), s.get('ry',-0.1), s.get('rz',-0.35), s.get('grip',0.5), m_idx)
    mode_name = MODES[m_idx]

    # Pre-mesh parametric coordinates (wing sweep, torso pitch, thruster vector, cockpit G-damper)
    wing_sweep_deg = round(18.0 + m_idx * 26.5 + 2.5 * math.sin(t), 1)
    torso_pitch_deg = round(4.0 + m_idx * 38.0, 1)
    thruster_kn = round(140.0 + m_idx * 215.0 + 12.0 * math.cos(t * 1.4), 1)
    damper_pct = round(99.4 - m_idx * 0.2, 1)

    premesh_code = (
        f"// GD01 PRE-MESH KERNEL [{mode_name}]\n"
        f"grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));\n"
        f"wing_sweep={wing_sweep_deg}deg | pitch={torso_pitch_deg}deg | thrust={thruster_kn}kN\n"
        f"verts=4096 | tris=12288 | cockpit_damper={damper_pct}%"
    )

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("CREATE TABLE IF NOT EXISTS gd01_mecha_premesh (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, mode TEXT, wing_deg REAL, thrust_kn REAL);")
    cur = con.execute("INSERT INTO gd01_mecha_premesh (ts, mode, wing_deg, thrust_kn) VALUES (?, ?, ?, ?);", (t, mode_name, wing_sweep_deg, thruster_kn))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    sig = hashlib.sha256(f"GD01|{wal_id}|{mode_name}|{wing_sweep_deg}".encode()).hexdigest()[:16].upper()
    return {
        "ok": True,
        "wal_id": wal_id,
        "mode_idx": m_idx, "shm_seq": shm_seq,
        "mode": mode_name,
        "wing_sweep_deg": wing_sweep_deg,
        "torso_pitch_deg": torso_pitch_deg,
        "thruster_kn": thruster_kn,
        "damper_pct": damper_pct,
        "premesh_code": premesh_code,
        "sig": "0x" + sig,
    }
