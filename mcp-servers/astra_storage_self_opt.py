import gzip, json, os, shutil, sqlite3, subprocess, time
from pathlib import Path

HOME = Path("/data/data/com.termux/files/home")
BASE = HOME / "projects/GIT-BASH"
TMP = Path(os.getenv("TMPDIR", str(HOME / "../usr/tmp")))

def disk_free_mb(path=HOME):
    st = os.statvfs(str(path))
    return (st.f_bavail * st.f_frsize) // (1024 * 1024)

def compact_sqlite_dbs():
    compacted = 0
    for root in (BASE, HOME / "astra-enterprise-core", HOME / "live-command-center"):
        if not root.exists():
            continue
        for db in root.rglob("*.db"):
            try:
                con = sqlite3.connect(str(db), timeout=2.0)
                con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                con.execute("VACUUM;")
                con.close()
                compacted += 1
            except Exception:
                pass
    return compacted

def rotate_ndjson_ledgers(max_bytes=2 * 1024 * 1024, keep_lines=200):
    rotated = 0
    for lf in BASE.rglob("*.ndjson"):
        try:
            if lf.stat().st_size > max_bytes:
                lines = lf.read_text(errors="ignore").splitlines()
                archive = lf.with_name(f"{lf.stem}_{int(time.time())}.ndjson.gz")
                with gzip.open(archive, "wt", encoding="utf-8") as gz:
                    gz.write("\n".join(lines[:-keep_lines]) + "\n")
                lf.write_text("\n".join(lines[-keep_lines:]) + "\n")
                rotated += 1
        except Exception:
            pass
    return rotated

def prune_caches_and_backups():
    # Keep only 3 newest backup archives
    bdir = HOME / "astra-backups"
    if bdir.exists():
        arcs = sorted(bdir.glob("*.tar.gz"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in arcs[3:]:
            old.unlink(missing_ok=True)
    # Clear pip/npm caches & __pycache__
    for cdir in (HOME / ".cache/pip", HOME / ".npm/_cacache"):
        if cdir.exists():
            shutil.rmtree(cdir, ignore_errors=True)
    for pyc in BASE.rglob("__pycache__"):
        shutil.rmtree(pyc, ignore_errors=True)
    if TMP.exists():
        now = time.time()
        for item in TMP.glob("tmp*"):
            try:
                if now - item.stat().st_mtime > 3600:
                    if item.is_dir():
                        shutil.rmtree(item, ignore_errors=True)
                    else:
                        item.unlink(missing_ok=True)
            except Exception:
                pass

def optimize_git_repos():
    for repo in (BASE, HOME / "astra-enterprise-core"):
        if (repo / ".git").exists():
            subprocess.run(["git", "-C", str(repo), "gc", "--auto", "--prune=now"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

def run_self_optimization():
    before = disk_free_mb()
    dbs = compact_sqlite_dbs()
    rots = rotate_ndjson_ledgers()
    prune_caches_and_backups()
    optimize_git_repos()
    after = disk_free_mb()
    res = {
        "ok": True,
        "disk_free_before_mb": before,
        "disk_free_after_mb": after,
        "reclaimed_mb": max(0, after - before),
        "sqlite_compacted": dbs,
        "ledgers_rotated": rots
    }
    return res

if __name__ == "__main__":
    print(json.dumps(run_self_optimization()))
