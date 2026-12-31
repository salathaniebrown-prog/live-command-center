import time, json, sqlite3, hashlib
from pathlib import Path
from v592_15gw_hybrid_fabric import load_hybrid, save_hybrid

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
TARGET_T2 = 24

def step_phase_recovery(release_spike=False):
    st = load_hybrid()
    now = int(time.time())

    if release_spike:
        st["type1_kvm_vms"] = 48

    draw = round(6.2 + st["type1_kvm_vms"] * 0.09 + st["type2_sandbox_vms"] * 0.03, 2)
    st["active_draw_gw"] = draw
    t2 = int(st.get("type2_sandbox_vms", TARGET_T2))

    if draw >= 12.5 or t2 >= TARGET_T2:
        st["stable_since"] = 0
        st["last_ramp_ts"] = 0
        st["recovery_state"] = "NOMINAL_LOCKED" if t2 >= TARGET_T2 else "HOLDING_SHED_FLOOR"
        st["stable_sec"] = 0
        save_hybrid(st)
        return st

    stable_since = int(st.get("stable_since", 0))
    if stable_since == 0:
        stable_since = now
        st["stable_since"] = stable_since

    stable_sec = now - stable_since
    st["stable_sec"] = stable_sec

    if stable_sec < 60:
        st["recovery_state"] = f"STABILIZING_{stable_sec}S_OF_60S"
        save_hybrid(st)
        return st

    last_ramp = int(st.get("last_ramp_ts", 0))
    if now - last_ramp >= 15 and t2 < TARGET_T2:
        next_t2 = min(TARGET_T2, t2 + 4)
        next_draw = round(6.2 + st["type1_kvm_vms"] * 0.09 + next_t2 * 0.03, 2)
        if next_draw < 13.0:
            st["type2_sandbox_vms"] = next_t2
            st["active_draw_gw"] = next_draw
            st["last_ramp_ts"] = now
            st["recovery_state"] = f"RAMPING_T2_{next_t2}_OF_{TARGET_T2}"

            digest = hashlib.sha256(f"{now}:RAMP:{next_t2}:{next_draw}".encode()).hexdigest()[:14]
            conn = sqlite3.connect(str(DB_PATH))
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("CREATE TABLE IF NOT EXISTS phase_recovery_log (id INTEGER PRIMARY KEY, ts INTEGER, t2 INTEGER, draw_gw REAL, sha TEXT);")
            conn.execute("INSERT INTO phase_recovery_log (ts, t2, draw_gw, sha) VALUES (?, ?, ?, ?);", (now, next_t2, next_draw, digest))
            conn.commit()
            conn.close()

    save_hybrid(st)
    return st
