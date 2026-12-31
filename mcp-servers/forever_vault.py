import sqlite3, json, hashlib, time, pathlib, sys

VAULT_DIR = pathlib.Path.home() / "projects/GIT-BASH/json_vault"
VAULT_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = VAULT_DIR / "forever_memory.db"
JSONL_PATH = VAULT_DIR / "forever_chain.jsonl"

def get_conn():
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=FULL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS memory_chain (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            tag TEXT NOT NULL,
            payload TEXT NOT NULL,
            prev_hash TEXT NOT NULL,
            sha256 TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn

def append_memory(tag, data):
    conn = get_conn()
    cur = conn.execute("SELECT sha256 FROM memory_chain ORDER BY seq DESC LIMIT 1")
    row = cur.fetchone()
    prev_hash = row[0] if row else "0" * 64
    ts = round(time.time(), 4)
    payload_str = json.dumps(data, sort_keys=True) if not isinstance(data, str) else data
    raw = f"{ts}|{tag}|{payload_str}|{prev_hash}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    conn.execute(
        "INSERT INTO memory_chain (ts, tag, payload, prev_hash, sha256) VALUES (?, ?, ?, ?, ?)",
        (ts, tag, payload_str, prev_hash, digest)
    )
    conn.execute("PRAGMA busy_timeout=10000;")
    try: conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
    except Exception: pass
    conn.commit()
    conn.close()
    entry = {"ts": ts, "tag": tag, "payload": payload_str, "prev": prev_hash, "sha256": digest}
    with open(JSONL_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    import subprocess; subprocess.run(["git", "-C", str(VAULT_DIR.parent), "add", "-A"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); subprocess.run(["git", "-C", str(VAULT_DIR.parent), "commit", "-m", f"Vault seal [{tag}]: {digest[:12]}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import subprocess; subprocess.run(["git", "-C", str(VAULT_DIR.parent), "add", "-A"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); subprocess.run(["git", "-C", str(VAULT_DIR.parent), "commit", "-m", f"Vault seal [{tag}]: {digest[:12]}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return digest

def recall_memory(limit=10, tag=None):
    conn = get_conn()
    if tag:
        rows = conn.execute("SELECT seq, ts, tag, payload, sha256 FROM memory_chain WHERE tag=? ORDER BY seq DESC LIMIT ?", (tag, limit)).fetchall()
    else:
        rows = conn.execute("SELECT seq, ts, tag, payload, sha256 FROM memory_chain ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "save":
        tag = sys.argv[2] if len(sys.argv) > 2 else "CORE"
        msg = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else "checkpoint"
        h = append_memory(tag, msg)
        print(f"[VAULT SEALED] tag={tag} sha256={h[:16]}...")
    else:
        rows = recall_memory(5)
        print(f"[VAULT ONLINE] entries={len(rows)} db={DB_PATH.name}")
        for r in rows:
            print(f" #{r[0]} [{r[2]}] {r[3][:60]} | {r[4][:12]}")
