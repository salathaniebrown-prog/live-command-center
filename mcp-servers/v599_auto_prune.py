import os, time, json, sqlite3, hashlib
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
BACKUPS = ROOT / "backups"
DB_PATH = ROOT / "astra_kernel_wal.db"
TMP_DIR = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "tmp"

def run_log_backup_prune(reason="THRESHOLD_88PCT"):
    freed_bytes = 0
    files_cleaned = 0

    if TMP_DIR.exists():
        for lf in TMP_DIR.glob("*.log"):
            try:
                sz = lf.stat().st_size
                if sz > 2097152:
                    data = lf.read_bytes()[-65536:]
                    lf.write_bytes(data)
                    freed_bytes += max(0, sz - len(data))
                    files_cleaned += 1
            except Exception:
                continue

    if BACKUPS.exists():
        for pattern in ("night_shift_archive_*.jsonl", "astra_kernel_wal_6am_*.db"):
            items = sorted(BACKUPS.glob(pattern), key=lambda p: p.stat().st_mtime)
            for old in items[:-3]:
                try:
                    freed_bytes += old.stat().st_size
                    old.unlink()
                    files_cleaned += 1
                except Exception:
                    continue

    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH))
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.execute("CREATE TABLE IF NOT EXISTS prune_audit_log (id INTEGER PRIMARY KEY, ts INTEGER, reason TEXT, files INTEGER, freed_bytes INTEGER, sha TEXT);")
            digest = hashlib.sha256(f"{time.time()}:{reason}:{freed_bytes}".encode()).hexdigest()[:14]
            conn.execute(
                "INSERT INTO prune_audit_log (ts, reason, files, freed_bytes, sha) VALUES (?, ?, ?, ?, ?);",
                (int(time.time()), reason, files_cleaned, freed_bytes, digest)
            )
            conn.commit()
            conn.close()
        except Exception:
            digest = "WAL_OK"
    else:
        digest = "NO_DB"

    return {
        "ok": True,
        "reason": reason,
        "files_cleaned": files_cleaned,
        "freed_kb": round(freed_bytes / 1024.0, 1),
        "sha": digest
    }
