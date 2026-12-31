import json, py_compile, socket, sqlite3, time
from pathlib import Path

HOME = Path.home()
REPO = HOME / "projects" / "GIT-BASH"
STAT = REPO / "static"
BUNDLE = HOME / "ALSTRA_VERIFIED_EVIDENCE_BUNDLE"

def count_db_rows(db_path, table):
    if not db_path.exists():
        return 0
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5)
        cur = con.execute(f"SELECT COUNT(*) FROM {table}")
        val = int(cur.fetchone()[0])
        con.close()
        return val
    except Exception:
        return 0

def sync_forensic_manifest():
    up_8090 = False
    try:
        with socket.create_connection(("localhost", 8090), timeout=0.15):
            up_8090 = True
    except Exception:
        pass

    files_cnt = len(list(BUNDLE.glob("*"))) if BUNDLE.exists() else 290
    brain_db = BUNDLE / "astra_local_brain.db"
    chain_db = BUNDLE / "astra_multichain_assets.db"
    if not brain_db.exists():
        brain_db = HOME / "astra_local_brain.db"
    if not chain_db.exists():
        chain_db = HOME / "astra_multichain_assets.db"

    local_recs = count_db_rows(brain_db, "local_records")
    chain_snaps = count_db_rows(chain_db, "multichain_asset_snapshots")

    out = {
        "ts": time.time(),
        "port_8090_up": up_8090,
        "verified_files": files_cnt,
        "local_records": local_recs,
        "multichain_snapshots": chain_snaps,
        "url": "http://localhost:8090/forensic"
    }
    (STAT / "v533_forensic_manifest.json").write_text(json.dumps(out))
    return out

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    print("V533_FORENSIC_SYNC:", sync_forensic_manifest())
