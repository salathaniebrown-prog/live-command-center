#!/usr/bin/env python3
import hashlib, json, sqlite3, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
DB = BASE / "astra_datalab.db"
OUT = BASE / "telemetry/vm_mesh"
OUT.mkdir(parents=True, exist_ok=True)

STORAGE_TOPOLOGY = {
    "critical_threshold_pct": 85.0,
    "pools": [
        {"pool": "NVMe-Tier0-AI", "hypervisor": "KVM/AHV", "allocated_tb": 88.0, "total_tb": 100.0, "vg": "vg_ai_data", "lv": "/dev/vg_ai_data/lv_models", "fs": "xfs"},
        {"pool": "NVMe-Tier1-DB", "hypervisor": "ESXi/vSAN", "allocated_tb": 41.0, "total_tb": 64.0, "vg": "vg_wal_db", "lv": "/dev/vg_wal_db/lv_sqlite", "fs": "ext4"},
    ],
    "lvm_execution_pipeline": [
        "1. Hypervisor VMDK/QCOW2 resize & guest SCSI rescan: echo 1 > /sys/class/block/sdb/device/rescan",
        "2. Inspect unallocated space: lsblk -o NAME,SIZE,TYPE,MOUNTPOINT && parted -l",
        "3. Initialize physical volume: pvcreate /dev/sdb1",
        "4. Extend volume group: vgextend vg_ai_data /dev/sdb1",
        "5. Extend logical volume (+100%FREE): lvextend -l +100%FREE /dev/vg_ai_data/lv_models",
        "6. Online filesystem grow: xfs_growfs /mnt/models  # or resize2fs /dev/vg_wal_db/lv_sqlite",
    ],
}

def evaluate_storage_and_trigger():
    ts = int(time.time())
    triggers = []
    for p in STORAGE_TOPOLOGY["pools"]:
        util = round((p["allocated_tb"] / p["total_tb"]) * 100.0, 1)
        p["util_pct"] = util
        if util >= STORAGE_TOPOLOGY["critical_threshold_pct"]:
            triggers.append({
                "playbook": "PC-AUTO-EXPAND-LUN-V3",
                "pool": p["pool"],
                "util_pct": util,
                "action": f"Expand {p['lv']} (+20TB) via {p['fs']} online grow",
                "status": "TRIGGERED",
            })

    payload = {"ts": ts, "version": "v1124", "storage": STORAGE_TOPOLOGY, "prism_triggers": triggers}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    payload["sha256"] = digest

    with sqlite3.connect(DB, timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""CREATE TABLE IF NOT EXISTS storage_lvm_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, pools_checked INTEGER, triggers_fired INTEGER, sha256 TEXT
        )""")
        conn.execute("INSERT INTO storage_lvm_audit (ts, pools_checked, triggers_fired, sha256) VALUES (?, ?, ?, ?)",
                     (ts, len(STORAGE_TOPOLOGY["pools"]), len(triggers), digest))

    (OUT / f"storage_lvm_{ts}.json").write_text(json.dumps(payload, indent=2))
    for old in sorted(OUT.glob("storage_lvm_*.json"))[:-200]:
        old.unlink(missing_ok=True)
    return {"status": "EVALUATED", "triggers_fired": len(triggers), "sha256": digest[:16]}

if __name__ == "__main__":
    print(json.dumps(evaluate_storage_and_trigger()))
