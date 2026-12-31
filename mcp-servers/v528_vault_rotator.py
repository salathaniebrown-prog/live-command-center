import json, py_compile, subprocess, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
VAULT = REPO / "json_vault"
STAT = REPO / "static"
LAST_FILE = STAT / "v528_last_snap.txt"

def export_snapshot(force=False):
    now = int(time.time())
    last = int(LAST_FILE.read_text().strip()) if LAST_FILE.exists() else 0
    if not force and (now - last) < 3600:
        return None
    VAULT.mkdir(parents=True, exist_ok=True)
    LAST_FILE.write_text(str(now))
    head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True).strip()
    tags = subprocess.check_output(["git", "-C", str(REPO), "tag", "--sort=-creatordate"], text=True).splitlines()[:10]
    guard = json.loads((STAT / "v513_guard_state.json").read_text()) if (STAT / "v513_guard_state.json").exists() else {}
    workers = json.loads((STAT / "v524_worker_status.json").read_text()) if (STAT / "v524_worker_status.json").exists() else {}
    out = VAULT / f"snapshot_v528_{now}.json"
    out.write_text(json.dumps({"version":"v528","ts":now,"head":head,"tags":tags,"guard":guard,"workers":workers}, indent=2))
    snaps = sorted(VAULT.glob("snapshot_v52*.json"))
    for old in snaps[:-10]:
        old.unlink(missing_ok=True)
    return out.name

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    print("V528_SNAPSHOT:", export_snapshot(force=True))

def capture_with_astatus(force=True):
    fn = export_snapshot(force=force)
    if not fn:
        return None
    p = VAULT / fn
    data = json.loads(p.read_text())
    res = subprocess.run(["bash", "-ic", "astatus --all"], capture_output=True, text=True, timeout=8)
    data["astatus"] = res.stdout or res.stderr
    p.write_text(json.dumps(data, indent=2))
    return fn

def list_snapshots():
    return [f.name for f in sorted(VAULT.glob("snapshot_v52*.json"), reverse=True)[:10]]

def restore_snapshot(name):
    src = VAULT / Path(name).name
    if not src.exists():
        return False
    data = json.loads(src.read_text())
    if data.get("guard"):
        (STAT / "v513_guard_state.json").write_text(json.dumps(data["guard"]))
    if data.get("workers"):
        (STAT / "v524_worker_status.json").write_text(json.dumps(data["workers"]))
    return True
