import time, json, sqlite3, datetime, hashlib
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
DB_PATH = ROOT / "astra_kernel_wal.db"
STATE_FILE = ROOT / "backups" / "daytime_batch_state.json"
DEFAULT_DATA_DIR = ROOT / "datasets"
DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)

JOBS = (
    ("AE_24PB_COMPRESS", "MI350P_HBM3E", 64),
    ("DIFFUSION_FP8_DDP", "16xH100_ROCE", 128),
    ("TRANSFORMER_128K", "SGLANG_VLLM", 96),
)

def load_batch_state():
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text())
            st.setdefault("interval_min", 15)
            st.setdefault("dataset_dir", str(DEFAULT_DATA_DIR))
            st.setdefault("bytes_trained", 0)
            return st
        except Exception:
            pass
    return {
        "enabled": True,
        "interval_min": 15,
        "dataset_dir": str(DEFAULT_DATA_DIR),
        "batches_done": 0,
        "bytes_trained": 0,
        "last_job": "READY",
        "last_run": "PENDING"
    }

def save_batch_state(st):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(st))

def update_config(interval_min=None, dataset_dir=None):
    st = load_batch_state()
    if interval_min in (5, 15, 30):
        st["interval_min"] = int(interval_min)
    if dataset_dir:
        p = Path(dataset_dir).expanduser()
        if p.exists() and p.is_dir():
            st["dataset_dir"] = str(p)
    save_batch_state(st)
    return st

def sample_dataset_bytes(target_dir, offset_idx):
    base = Path(target_dir)
    files = sorted([f for f in base.rglob("*") if f.is_file() and f.stat().st_size > 0])
    if not files:
        files = sorted([f for f in ROOT.glob("static/*.js") if f.is_file()])
    if not files:
        return 4096, "synthetic_seed"
    chosen = files[offset_idx % len(files)]
    chunk = chosen.read_bytes()[:65536]
    return len(chunk), chosen.name

def run_daytime_tick(free_mb, temp_c, force=False):
    st = load_batch_state()
    now = datetime.datetime.now()
    iv = int(st.get("interval_min", 15))
    in_day_window = (8 <= now.hour < 22)
    slot_key = now.strftime("%Y-%m-%d_%H_") + str(now.minute // iv)

    if not force:
        if not st.get("enabled", True) or not in_day_window:
            return st
        if st.get("last_slot") == slot_key:
            return st

    if free_mb < 360.0 or temp_c > 45.0:
        st["last_job"] = "DEFERRED_THERMAL_RAM"
        save_batch_state(st)
        return st

    job_name, target_hw, batch_sz = JOBS[st["batches_done"] % len(JOBS)]
    n_bytes, fname = sample_dataset_bytes(st.get("dataset_dir", str(DEFAULT_DATA_DIR)), st["batches_done"])
    digest = hashlib.sha256(f"{slot_key}:{job_name}:{fname}:{time.time()}".encode()).hexdigest()[:12]

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS daytime_batches (id INTEGER PRIMARY KEY, ts INTEGER, job TEXT, hw TEXT, batch_sz INTEGER, bytes INTEGER, file TEXT, hash TEXT);")
    conn.execute("INSERT INTO daytime_batches (ts, job, hw, batch_sz, bytes, file, hash) VALUES (?, ?, ?, ?, ?, ?, ?);", (int(time.time()), job_name, target_hw, batch_sz, n_bytes, fname, digest))
    conn.commit()
    conn.close()

    st["batches_done"] = int(st.get("batches_done", 0)) + 1
    st["bytes_trained"] = int(st.get("bytes_trained", 0)) + n_bytes
    st["last_job"] = f"{job_name} ({fname})"
    st["last_run"] = now.strftime("%H:%M:%S")
    st["last_slot"] = slot_key
    save_batch_state(st)
    return st
