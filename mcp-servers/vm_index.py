import os, queue, sqlite3
from pathlib import Path

HOME = Path.home()
DB_PATH = HOME / "projects/GIT-BASH/telemetry/astra_datalab.db"
WRITE_Q = queue.Queue()

SCAN_ROOTS = [
    HOME / "mesh3d_live/live-command-center",
    HOME / "projects",
    HOME / "astra-enterprise-core",
    HOME / "alstra-workspace",
    HOME / "eagle-eyes",
    HOME / ".astra_backups",
]

def index_all():
    projects, modules = [], []
    for root in SCAN_ROOTS:
        if not root.exists():
            continue
        for entry in sorted(root.iterdir()):
            if entry.name.startswith(".") and entry.name != ".astra_backups":
                continue
            if entry.is_dir():
                cnt = sum(1 for _ in entry.rglob("*") if _.is_file())
                projects.append({"name": entry.name, "path": str(entry), "files": cnt})
            elif entry.suffix in (".py", ".sh", ".js", ".db"):
                modules.append({"name": entry.name, "path": str(entry)})
    return projects, modules

def db_worker():
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0, check_same_thread=False)
    conn.execute("PRAGMA busy_timeout=15000;")
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS telemetry_events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, port INTEGER, event TEXT, payload TEXT);")
    conn.commit()
    while True:
        item = WRITE_Q.get()
        if item is None:
            break
        try:
            conn.execute("INSERT INTO telemetry_events (ts, port, event, payload) VALUES (?, ?, ?, ?);", item)
            conn.commit()
        except Exception:
            pass
        finally:
            WRITE_Q.task_done()
