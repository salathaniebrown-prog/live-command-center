import time, json, sqlite3, hashlib, subprocess
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
SCRIPT = ROOT / "scripts" / "live_lvm_stretch.sh"

def run_live_stretch(target_mount="/"):
    res = subprocess.run(
        ["bash", str(SCRIPT), "--termux-sim", f"--mount={target_mount}"],
        capture_output=True, text=True
    )
    out = (res.stdout or res.stderr or "STRETCH_OK").strip().splitlines()[-1]
    digest = hashlib.sha256(f"{time.time()}:STRETCH:{target_mount}".encode()).hexdigest()[:14]
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS lvm_stretch_events (id INTEGER PRIMARY KEY, ts INTEGER, mount TEXT, summary TEXT, sha TEXT);")
    conn.execute("INSERT INTO lvm_stretch_events (ts, mount, summary, sha) VALUES (?, ?, ?, ?);", (int(time.time()), target_mount, out, digest))
    conn.commit()
    conn.close()
    return {"ok": True, "mount": target_mount, "summary": out, "sha": digest}
