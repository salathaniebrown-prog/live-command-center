from v599_auto_prune import run_log_backup_prune
import os, time, json, sqlite3, hashlib
from pathlib import Path
from v597_lvm_stretch_api import run_live_stretch

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
LAST_AUTO_FILE = ROOT / "backups" / ".v598_last_auto_stretch"

def check_disk_threshold(simulate_92pct=False):
    st = os.statvfs(str(ROOT))
    total_b = st.f_blocks * st.f_frsize
    avail_b = st.f_bavail * st.f_frsize
    used_b = max(0, total_b - avail_b)
    pct = round((used_b / total_b) * 100.0, 1) if total_b > 0 else 0.0
    free_gb = round(avail_b / (1024.0 ** 3), 2)

    if simulate_92pct:
        pct = 92.4

    status = "DISK_NOMINAL"
    auto_action = "MONITORING"

    if pct >= 90.0:
        status = "DISK_CRIT_90PCT"
        now = int(time.time())
        last_ts = int(LAST_AUTO_FILE.read_text().strip()) if LAST_AUTO_FILE.exists() else 0
        if simulate_92pct or (now - last_ts >= 300):
            res = run_live_stretch("/")
            LAST_AUTO_FILE.parent.mkdir(parents=True, exist_ok=True)
            LAST_AUTO_FILE.write_text(str(now))
            auto_action = f"AUTO_STRETCHED_OK ({res.get('sha', 'WAL')})"
        else:
            auto_action = "STRETCH_COOLDOWN_ACTIVE"
    elif pct >= 88.0:
        status = "DISK_PRUNE_88PCT"
        pr = run_log_backup_prune("AUTO_88PCT")
        auto_action = f"PRUNED_{pr.get('files_cleaned',0)}F_{pr.get('freed_kb',0)}KB"
    elif pct >= 85.0:
        status = "DISK_WARN_85PCT"
        auto_action = "PRE_STRETCH_ARMED"

    return {
        "disk_used_pct": pct,
        "disk_free_gb": free_gb,
        "disk_status": status,
        "disk_action": auto_action
    }
