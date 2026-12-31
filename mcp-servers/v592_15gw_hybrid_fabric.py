import time, json, sqlite3, hashlib
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
STATE_FILE = ROOT / "backups" / "v592_hybrid_state.json"

DEFAULT_STATE = {
    "pipeline_gw": 15.0,
    "active_draw_gw": 11.4,
    "sdn_rtt_ms": 0.42,
    "direct_connect": "LOCKED_1.6TBPS",
    "type1_kvm_vms": 48,
    "type2_sandbox_vms": 24,
    "sync_mode": "ACTIVE_ACTIVE_DUAL_RING",
    "sync_lag_ms": 0.18,
    "lvm_vg": "vg_astra_24pb",
    "raid_level": "RAID10_NVME_OF",
    "fs_mounts": {
        "/mnt/astra_train": "14.0 PB (XFS)",
        "/mnt/astra_infer": "6.0 PB (XFS)",
        "/mnt/astra_wal": "4.0 PB (EXT4_JOURNAL)"
    },
    "replicated_commits": 0
}

def load_hybrid():
    if STATE_FILE.exists():
        try:
            d = json.loads(STATE_FILE.read_text())
            for k, v in DEFAULT_STATE.items():
                d.setdefault(k, v)
            return d
        except Exception:
            pass
    return dict(DEFAULT_STATE)

def save_hybrid(st):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(st))

def apply_hybrid_action(payload):
    st = load_hybrid()
    act = payload.get("action", "SYNC")
    if act == "PROVISION_VM":
        t1 = int(payload.get("type1_delta", 0))
        t2 = int(payload.get("type2_delta", 0))
        st["type1_kvm_vms"] = max(4, min(256, st["type1_kvm_vms"] + t1))
        st["type2_sandbox_vms"] = max(2, min(128, st["type2_sandbox_vms"] + t2))
        st["active_draw_gw"] = round(min(14.8, 6.2 + st["type1_kvm_vms"] * 0.09 + st["type2_sandbox_vms"] * 0.03), 2)
    elif act == "EXPAND_LVM":
        gb = int(payload.get("add_pb", 1))
        st["lvm_vg"] = f"vg_astra_{24 + gb}pb"
    elif act == "ACTIVE_SYNC":
        st["replicated_commits"] = int(st.get("replicated_commits", 0)) + 1
        st["sync_lag_ms"] = 0.14

    digest = hashlib.sha256(f"{time.time()}:{act}:{st['replicated_commits']}".encode()).hexdigest()[:16]
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS hybrid_sync_ledger (id INTEGER PRIMARY KEY, ts INTEGER, action TEXT, gw REAL, t1 INTEGER, t2 INTEGER, sha TEXT);")
    conn.execute(
        "INSERT INTO hybrid_sync_ledger (ts, action, gw, t1, t2, sha) VALUES (?, ?, ?, ?, ?, ?);",
        (int(time.time()), act, st["active_draw_gw"], st["type1_kvm_vms"], st["type2_sandbox_vms"], digest)
    )
    conn.commit()
    conn.close()
    save_hybrid(st)
    return st
