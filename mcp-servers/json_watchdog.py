import hashlib, json, os, sys, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
sys.path.insert(0, str(BASE))

from coding_core import repair_code_endings
from telemetry_spine import ROOTS, BASE as SPINE_BASE

SYNC_STATE = BASE / "watchdog_sync_state.json"
BACKUP_DIR = BASE / ".json_vault"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def hash_file(p: Path) -> str:
    h = hashlib.sha256()
    try:
        h.update(p.read_bytes())
        return h.hexdigest()
    except Exception:
        return ""

def scan_and_heal() -> dict:
    prev = json.loads(SYNC_STATE.read_text()) if SYNC_STATE.exists() else {}
    curr = {}
    healed = []
    restored = []

    for r in ROOTS:
        if not r.exists():
            continue
        for p in r.rglob("*.json"):
            if "node_modules" in p.parts or ".git" in p.parts or ".json_vault" in p.parts:
                continue
            rp = str(p.resolve())
            vault_copy = BACKUP_DIR / f"{hashlib.sha1(rp.encode()).hexdigest()[:12]}_{p.name}"
            try:
                json.loads(p.read_text(errors="ignore"))
            except Exception:
                res = repair_code_endings(rp)
                if res.get("ok"):
                    healed.append(p.name)
                elif vault_copy.exists():
                    p.write_text(vault_copy.read_text())
                    restored.append(p.name)

            try:
                valid_raw = p.read_text(errors="ignore")
                json.loads(valid_raw)
                vault_copy.write_text(valid_raw)
                curr[rp] = hash_file(p)
            except Exception:
                pass

    for old_rp in prev:
        op = Path(old_rp)
        if not op.exists() and old_rp.startswith(str(SPINE_BASE.resolve())):
            vault_copy = BACKUP_DIR / f"{hashlib.sha1(old_rp.encode()).hexdigest()[:12]}_{op.name}"
            if vault_copy.exists() and op.name in {"mesh_state.json", "mesh_snapshot.json", "manifest_telemetry.json"}:
                op.write_text(vault_copy.read_text())
                curr[old_rp] = hash_file(op)
                restored.append(op.name)

    report = {
        "watchdog": "JSON-FS-WATCHDOG-SYNC",
        "epoch": int(time.time()),
        "tracked_count": len(curr),
        "healed": healed,
        "restored": restored,
        "hashes": curr,
    }
    SYNC_STATE.write_text(json.dumps(report, indent=2) + "\n")
    return report

if __name__ == "__main__":
    print(json.dumps(scan_and_heal(), indent=2))
