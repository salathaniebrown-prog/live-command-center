import glob, os, shutil, sqlite3, tarfile, time

BASE = os.path.expanduser("~/projects/GIT-BASH")
VAULT = os.path.join(BASE, "backups", "forever_vault")

def create_snapshot(label="auto"):
    os.makedirs(VAULT, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    arc = os.path.join(VAULT, f"astra_{label}_{ts}.tar.gz")
    with tarfile.open(arc, "w:gz") as tar:
        for folder in ("mcp-servers", "static", "reports"):
            full = os.path.join(BASE, folder)
            if os.path.exists(full):
                tar.add(full, arcname=folder)
        for db in glob.glob(os.path.join(BASE, "vault", "*.db")):
            tmp_db = db + ".snap"
            src = sqlite3.connect(db)
            dst = sqlite3.connect(tmp_db)
            src.backup(dst)
            dst.close()
            src.close()
            tar.add(tmp_db, arcname=os.path.join("vault", os.path.basename(db)))
            os.remove(tmp_db)
    # Keep newest 15 snapshots so storage stays clean
    snaps = sorted(glob.glob(os.path.join(VAULT, "astra_*.tar.gz")))
    for old in snaps[:-15]:
        os.remove(old)
    return arc

if __name__ == "__main__":
    print("SNAPSHOT_SEALED ->", create_snapshot("manual"))
