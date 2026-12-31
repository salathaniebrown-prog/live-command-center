#!/data/data/com.termux/files/usr/bin/python3
import os, sqlite3, time, json, hashlib, base64, urllib.request

REPO = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(REPO, "astra_v343_worlds.db")
GALLERY_DIR = os.path.join(REPO, "gallery")
LOG_FILE = os.path.join(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"), "tmp/astra_8355_tsdb.log")
INFLUX_URL = os.environ.get("ASTRA_INFLUX_URL", "http://localhost:8086/api/v2/write?org=astra&bucket=telemetry&precision=ns")

os.makedirs(GALLERY_DIR, exist_ok=True)

def init_wal():
    con = sqlite3.connect(DB_PATH, timeout=15.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("PRAGMA busy_timeout=15000;")
    con.execute("""
        CREATE TABLE IF NOT EXISTS tsdb_snapshot_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            canvas_id TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            file_path TEXT NOT NULL,
            meta_json TEXT
        )
    """)
    con.commit()
    return con

def push_influx(measurement, tags, fields):
    t_str = ",".join(f"{k}={v}" for k, v in tags.items())
    f_str = ",".join(f"{k}={v}" for k, v in fields.items())
    payload = f"{measurement},{t_str} {f_str} {time.time_ns()}".encode("utf-8")
    req = urllib.request.Request(INFLUX_URL, data=payload, method="POST")
    try:
        urllib.request.urlopen(req, timeout=0.2)
        return "INFLUX:OK"
    except Exception:
        return "INFLUX:LOCAL_WAL_ONLY"

def record_canvas_snapshot(canvas_id, data_url, meta=None):
    ts = time.time()
    meta = meta or {}
    raw_b64 = data_url.split(",", 1)[1] if "," in data_url else data_url
    img_bytes = base64.b64decode(raw_b64)
    sha = hashlib.sha256(img_bytes).hexdigest()
    fname = f"{canvas_id}_{int(ts)}_{sha[:12]}.png"
    fpath = os.path.join(GALLERY_DIR, fname)

    if not os.path.exists(fpath):
        with open(fpath, "wb") as f:
            f.write(img_bytes)

    con = init_wal()
    con.execute(
        "INSERT INTO tsdb_snapshot_index (ts, canvas_id, sha256, file_path, meta_json) VALUES (?, ?, ?, ?, ?)",
        (ts, canvas_id, sha, fpath, json.dumps(meta))
    )
    con.commit()
    con.close()

    influx_state = push_influx(
        "holographic_canvas_capture",
        {"node": "greensboro-01", "canvas": canvas_id},
        {"bytes": len(img_bytes), "sha_prefix": f'"{sha[:12]}"'}
    )
    line = f"[{time.strftime('%H:%M:%S')}] TSDB_CAPTURE canvas={canvas_id} bytes={len(img_bytes)} sha={sha[:12]} {influx_state}"
    with open(LOG_FILE, "a") as lf:
        lf.write(line + "\n")
    return {"ok": True, "sha256": sha[:12], "file": fname, "log": line, "influx": influx_state}

def tail_tsdb_logs(n=12):
    if not os.path.exists(LOG_FILE):
        return ["[TSDB] Ready — waiting for CAPTURE CANVASES event..."]
    with open(LOG_FILE, "r") as lf:
        return [l.rstrip() for l in lf.readlines()[-n:]]

if __name__ == "__main__":
    c = init_wal()
    c.close()
    print("[OK] tsdb_telemetry_bridge.py initialized")
