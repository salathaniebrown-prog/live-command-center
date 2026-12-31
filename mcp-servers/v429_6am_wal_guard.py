import os, time, glob, sqlite3

ROOT = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(ROOT, "astra_v343_worlds.db")
SNAP_DIR = os.path.join(ROOT, "backups")
TARGET_HHMM = "06:00"

def run_wal_snapshot(tag="6am_auto"):
    os.makedirs(SNAP_DIR, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    dst_db = os.path.join(SNAP_DIR, f"astra_v343_worlds_{tag}_{ts}.db")
    src = sqlite3.connect(DB_PATH, timeout=5.0)
    dst = sqlite3.connect(dst_db)
    src.backup(dst)
    dst.close()
    src.execute("CREATE TABLE IF NOT EXISTS v427_mission_bus (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, directive TEXT, online_count INTEGER)")
    src.execute(
        "INSERT INTO v427_mission_bus (ts, directive, online_count) VALUES (?, ?, ?)",
        (time.strftime("%Y-%m-%d %H:%M:%S"), f"06:00 AM AUTO WAL SNAPSHOT SAVED: {os.path.basename(dst_db)}", 8),
    )
    src.commit()
    src.close()
    snaps = sorted(glob.glob(os.path.join(SNAP_DIR, f"astra_v343_worlds_{tag}_*.db")))
    for old in snaps[:-7]:
        os.remove(old)

if __name__ == "__main__":
    last_date = ""
    while True:
        now_hhmm = time.strftime("%H:%M")
        today = time.strftime("%Y-%m-%d")
        if now_hhmm == TARGET_HHMM and last_date != today:
            try:
                run_wal_snapshot("6am_auto")
                last_date = today
            except Exception:
                pass
        time.sleep(20)
