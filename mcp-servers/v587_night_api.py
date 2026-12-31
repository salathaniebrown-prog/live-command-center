import json
from pathlib import Path

BACKUPS = Path.home() / "projects" / "GIT-BASH" / "backups"
LOG_FILE = BACKUPS / "night_shift_telemetry.jsonl"
LAST_6AM_FILE = BACKUPS / ".last_6am_date"

def get_night_summary():
    entries = 0
    healed_total = 0
    min_ram = None
    last_ts = "STARTING"
    if LOG_FILE.exists():
        for line in LOG_FILE.read_text(errors="ignore").splitlines()[-200:]:
            try:
                d = json.loads(line)
                entries += 1
                healed_total += len(d.get("healed_ports") or [])
                ram = float(d.get("free_ram_mb", 512.0))
                if min_ram is None or ram < min_ram:
                    min_ram = ram
                last_ts = d.get("ts", last_ts)
            except Exception:
                continue
    last_6am = LAST_6AM_FILE.read_text().strip() if LAST_6AM_FILE.exists() else "PENDING 06:00"
    return {
        "night_guard": "ACTIVE",
        "night_samples": entries,
        "night_healed": healed_total,
        "night_min_ram": min_ram if min_ram is not None else 512.0,
        "night_last_ts": last_ts,
        "night_6am_seal": last_6am
    }
