import time, shutil
from pathlib import Path

BACKUPS = Path.home() / "projects" / "GIT-BASH" / "backups"
LOG_FILE = BACKUPS / "night_shift_telemetry.jsonl"

def reset_night_shift():
    BACKUPS.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 0:
        arch = BACKUPS / f"night_shift_archive_{int(time.time())}.jsonl"
        shutil.copy2(LOG_FILE, arch)
    LOG_FILE.write_text("")
    return {"reset": True, "ts": int(time.time())}
