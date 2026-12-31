import time, json, sqlite3, hashlib
from pathlib import Path
from v592_15gw_hybrid_fabric import load_hybrid, save_hybrid

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"

def evaluate_phase_gate(force_spike=False):
    st = load_hybrid()
    if force_spike:
        st["type1_kvm_vms"] = 96
        st["type2_sandbox_vms"] = 64

    draw = round(6.2 + st["type1_kvm_vms"] * 0.09 + st["type2_sandbox_vms"] * 0.03, 2)
    phase = "PHASE-0_NOMINAL"
    shed_note = "ALL_TIERS_FULL"

    if draw >= 14.5:
        phase = "PHASE-2_BBU_PEAK_SHAVE"
        st["type2_sandbox_vms"] = 2
        draw = round(6.2 + st["type1_kvm_vms"] * 0.09 + st["type2_sandbox_vms"] * 0.03, 2)
        shed_note = "TYPE2_FLOOR_2VM + RACK_BBU_SHAVE + 20xDIESEL_PREWARM"
    elif draw >= 13.5:
        phase = "PHASE-1_SANDBOX_SHED"
        st["type2_sandbox_vms"] = max(4, st["type2_sandbox_vms"] // 2)
        draw = round(6.2 + st["type1_kvm_vms"] * 0.09 + st["type2_sandbox_vms"] * 0.03, 2)
        shed_note = "TYPE2_THROTTLED_50PCT | TYPE1_H100_MI350P_100PCT"

    st["active_draw_gw"] = draw
    st["shed_phase"] = phase
    st["shed_note"] = shed_note
    save_hybrid(st)

    if phase != "PHASE-0_NOMINAL" or force_spike:
        digest = hashlib.sha256(f"{time.time()}:{phase}:{draw}".encode()).hexdigest()[:14]
        conn = sqlite3.connect(str(DB_PATH))
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("CREATE TABLE IF NOT EXISTS phase_shed_events (id INTEGER PRIMARY KEY, ts INTEGER, phase TEXT, draw_gw REAL, t1 INTEGER, t2 INTEGER, sha TEXT);")
        conn.execute(
            "INSERT INTO phase_shed_events (ts, phase, draw_gw, t1, t2, sha) VALUES (?, ?, ?, ?, ?, ?);",
            (int(time.time()), phase, draw, st["type1_kvm_vms"], st["type2_sandbox_vms"], digest)
        )
        conn.commit()
        conn.close()
    return st
