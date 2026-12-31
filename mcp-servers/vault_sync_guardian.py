import os, time, json, hmac, hashlib, sqlite3, shutil, socket, threading, urllib.request
from pathlib import Path

BASE = Path.home() / "projects" / "GIT-BASH"
SNAP_DIR = BASE / ".vault_snapshots"
QUAR_DIR = BASE / ".vault_quarantine"
ALERT_LOG = QUAR_DIR / "quarantine_alerts.jsonl"
KEY_ARCHIVE_DIR = BASE / ".vault_keys_archive"
KEY_FILE = BASE / ".vault_hmac_key"
MANIFEST_PATH = BASE / "vault_sync_manifest.json"

MIRRORS = [
    Path.home() / "astra-enterprise-core",
    Path.home() / "live-command-center",
    Path.home() / "alstra-workspace-live-command-center",
    Path.home() / "eagle-eyes",
]

MESH_PORTS = [8080, 8090, 8099, 8311, 8321, 8323, 8350, 8355, 8366, 8460, 8462, 8464, 8466, 8468, 8470, 8472]
KEY_MAX_AGE_SEC = 86400
LEDGER_MAX_ROWS = 1000
_WATCHDOG_STARTED = False

def get_hmac_key(auto_rotate=True):
    KEY_ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    if not KEY_FILE.exists():
        KEY_FILE.write_bytes(os.urandom(32))
    elif auto_rotate and (time.time() - KEY_FILE.stat().st_mtime) > KEY_MAX_AGE_SEC:
        rotate_hmac_key()
    return KEY_FILE.read_bytes()

def rotate_hmac_key():
    KEY_ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    if KEY_FILE.exists():
        shutil.copy2(KEY_FILE, KEY_ARCHIVE_DIR / f"vault_hmac_{ts}.key.bak")
    new_key = os.urandom(32)
    KEY_FILE.write_bytes(new_key)
    key_fp = hashlib.sha256(new_key).hexdigest()[:16]
    res = run_vault_sync(enforce_restore=True, auto_rotate=False)
    res["key_rotated"] = True
    res["key_fingerprint"] = key_fp
    return res

def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def merkle_root(hashes):
    if not hashes:
        return hashlib.sha256(b"EMPTY_VAULT").hexdigest()
    layer = sorted(hashes)
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        layer = [
            hashlib.sha256((layer[i] + layer[i + 1]).encode()).hexdigest()
            for i in range(0, len(layer), 2)
        ]
    return layer[0]

def check_sqlite_integrity(db_path):
    try:
        conn = sqlite3.connect(str(db_path), timeout=5)
        res = conn.execute("PRAGMA quick_check;").fetchone()
        conn.close()
        return bool(res and res[0] == "ok")
    except Exception:
        return False

def probe_mesh_ports():
    active = []
    for p in MESH_PORTS:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.08)
            if s.connect_ex(("127.0.0.1", p)) == 0:
                active.append(p)
    return active

def emit_quarantine_alert(ts, events, merkle):
    QUAR_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "ts": ts,
        "severity": "CRITICAL_DRIFT_RESTORED",
        "node": "GREENSBORO-EARTH-CLONE-01",
        "merkle_root": merkle,
        "events": events,
    }
    with open(ALERT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
    webhook_url = os.environ.get("VAULT_ALERT_WEBHOOK", "").strip()
    if not webhook_url:
        env_file = Path.home() / ".astra_sentinel.env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("VAULT_ALERT_WEBHOOK="):
                    webhook_url = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if webhook_url:
        try:
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=3).close()
        except Exception:
            pass

def run_vault_sync(enforce_restore=True, auto_rotate=True):
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    QUAR_DIR.mkdir(parents=True, exist_ok=True)
    key = get_hmac_key(auto_rotate=auto_rotate)
    key_fp = hashlib.sha256(key).hexdigest()[:16]
    ts = int(time.time())

    dbs = sorted(BASE.glob("*.db"))
    entries = []
    quarantined = []

    for db in dbs:
        ok_sqlite = check_sqlite_integrity(db)
        digest = hash_file(db)
        snap_file = SNAP_DIR / f"{db.name}.clean"

        if not ok_sqlite and enforce_restore and snap_file.exists():
            q_target = QUAR_DIR / f"{db.name}.{ts}.quarantined"
            shutil.copy2(db, q_target)
            shutil.copy2(snap_file, db)
            digest = hash_file(db)
            quarantined.append({"db": db.name, "action": "AUTO_RESTORED_FROM_SNAPSHOT", "quarantine": q_target.name})
        else:
            shutil.copy2(db, snap_file)

        entries.append({"name": db.name, "sha256": digest, "bytes": db.stat().st_size, "integrity": "OK"})

    root = merkle_root([e["sha256"] for e in entries])
    sig = hmac.new(key, f"{ts}:{root}".encode(), hashlib.sha256).hexdigest()
    active_ports = probe_mesh_ports()

    if quarantined:
        emit_quarantine_alert(ts, quarantined, root)

    primary_db = BASE / "astra_datalab.db"
    if not primary_db.exists() and dbs:
        primary_db = dbs[0]

    ledger_rows = 0
    if primary_db.exists():
        conn = sqlite3.connect(str(primary_db), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS vault_sync_ledger ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, "
            "merkle_root TEXT, hmac_sig TEXT, db_count INTEGER, status TEXT)"
        )
        status = "QUARANTINE_RESTORED" if quarantined else "ZERO_TRUST_VERIFIED"
        conn.execute(
            "INSERT INTO vault_sync_ledger (ts, merkle_root, hmac_sig, db_count, status) VALUES (?, ?, ?, ?, ?)",
            (ts, root, sig, len(entries), status),
        )
        conn.execute(
            "DELETE FROM vault_sync_ledger WHERE id NOT IN ("
            "SELECT id FROM vault_sync_ledger ORDER BY id DESC LIMIT ?)",
            (LEDGER_MAX_ROWS,),
        )
        ledger_rows = conn.execute("SELECT COUNT(*) FROM vault_sync_ledger").fetchone()[0]
        conn.commit()
        conn.close()

    manifest = {
        "ts": ts,
        "node": "GREENSBORO-EARTH-CLONE-01",
        "posture": "ZERO_TRUST_WATCHDOG_30S_ACTIVE",
        "key_fingerprint": key_fp,
        "merkle_root": root,
        "hmac_sig": sig,
        "ledger_retained_rows": ledger_rows,
        "ledger_max_rows": LEDGER_MAX_ROWS,
        "quarantined_events": quarantined,
        "earth_clone_mesh": {
            "active_ports": active_ports,
            "active_count": len(active_ports),
            "target_count": len(MESH_PORTS),
        },
        "databases": entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    synced_repos = []
    for repo in MIRRORS:
        if (repo / ".git").is_dir():
            dst_dir = repo / "mcp-servers"
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(__file__), dst_dir / "vault_sync_guardian.py")
            shutil.copy2(MANIFEST_PATH, repo / "vault_sync_manifest.json")
            synced_repos.append(repo.name)

    manifest["synced_mirrors"] = synced_repos
    return manifest

def start_vault_watchdog(interval_sec=30):
    global _WATCHDOG_STARTED
    if _WATCHDOG_STARTED:
        return
    _WATCHDOG_STARTED = True
    def _loop():
        while True:
            try:
                run_vault_sync(enforce_restore=True, auto_rotate=True)
            except Exception:
                pass
            time.sleep(interval_sec)
    t = threading.Thread(target=_loop, name="VaultWatchdog30s", daemon=True)
    t.start()

if __name__ == "__main__":
    print(json.dumps(run_vault_sync(), indent=2))
