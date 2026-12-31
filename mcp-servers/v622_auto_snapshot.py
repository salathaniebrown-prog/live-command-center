import zlib, time, json, sqlite3, hashlib
from pathlib import Path
from v601_ar_exporter import build_usda_scene

ROOT = Path.home() / "projects" / "GIT-BASH"
SNAP_DIR = ROOT / "backups" / "snapshots"
SNAP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = ROOT / "astra_kernel_wal.db"

def save_auto_bundle(webp_b64="", mode="AUTO_5M"):
    ts = int(time.time())
    usda_res = build_usda_scene()
    bundle = {
        "ts": ts,
        "mode": mode,
        "coords": "36.07N 79.79W (Greensboro, NC)",
        "webp_frame": webp_b64,
        "usda_scene": usda_res.get("usda", "")
    }
    raw_bytes = json.dumps(bundle).encode("utf-8")
    comp_bytes = zlib.compress(raw_bytes, level=9)
    sha = hashlib.sha256(comp_bytes).hexdigest()[:14]

    out_path = SNAP_DIR / f"astra_bundle_{ts}.json.zlib"
    out_path.write_bytes(comp_bytes)

    snaps = sorted(SNAP_DIR.glob("astra_bundle_*.json.zlib"), key=lambda p: p.stat().st_mtime)
    for old in snaps[:-10]:
        old.unlink(missing_ok=True)

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS auto_bundle_log (id INTEGER PRIMARY KEY, ts INTEGER, mode TEXT, raw_b INTEGER, comp_b INTEGER, sha TEXT);")
    conn.execute("INSERT INTO auto_bundle_log (ts, mode, raw_b, comp_b, sha) VALUES (?, ?, ?, ?, ?);", (ts, mode, len(raw_bytes), len(comp_bytes), sha))
    conn.commit()
    conn.close()

    return {
        "ok": True,
        "ts": ts,
        "mode": mode,
        "raw_kb": round(len(raw_bytes) / 1024.0, 1),
        "comp_kb": round(len(comp_bytes) / 1024.0, 1),
        "sha": sha,
        "count": min(10, len(snaps)),
        "bundle_json": json.dumps(bundle)
    }
