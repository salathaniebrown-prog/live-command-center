#!/usr/bin/env python3
import hashlib, json, shutil, socket, sqlite3, time
from collections import OrderedDict
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
DB = BASE / "astra_datalab.db"
MAX_MEM_ITEMS = 512
MAX_DB_ROWS = 2000
MIN_FREE_MB = 1024

class AstraAutoCache:
    def __init__(self):
        self._mem = OrderedDict()
        self.hits = 0
        self.misses = 0
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(str(DB), timeout=15.0) as conn:
            conn.execute("PRAGMA busy_timeout=15000;")
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("""CREATE TABLE IF NOT EXISTS astra_kv_cache (
                k TEXT PRIMARY KEY,
                v TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                sha256 TEXT NOT NULL
            )""")

    def _redis_ping(self) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", 6379), timeout=0.15) as s:
                s.sendall(b"PING\r\n")
                return b"PONG" in s.recv(16)
        except Exception:
            return False

    def put(self, key: str, value, ttl_sec: int = 3600) -> dict:
        now = int(time.time())
        raw = json.dumps(value, sort_keys=True)
        digest = hashlib.sha256(raw.encode()).hexdigest()

        if key in self._mem:
            self._mem.move_to_end(key)
        self._mem[key] = (raw, now + ttl_sec, digest)
        while len(self._mem) > MAX_MEM_ITEMS:
            self._mem.popitem(last=False)

        with sqlite3.connect(str(DB), timeout=15.0) as conn:
            conn.execute("PRAGMA busy_timeout=15000;")
            conn.execute(
                "INSERT OR REPLACE INTO astra_kv_cache (k, v, expires_at, updated_at, sha256) VALUES (?, ?, ?, ?, ?)",
                (key, raw, now + ttl_sec, now, digest),
            )
        return {"key": key, "tier": "L1-MEM+L2-WAL", "sha256": digest[:16]}

    def get(self, key: str):
        now = int(time.time())
        if key in self._mem:
            raw, exp, _ = self._mem[key]
            if exp > now:
                self._mem.move_to_end(key)
                self.hits += 1
                return json.loads(raw)
            del self._mem[key]

        with sqlite3.connect(str(DB), timeout=15.0) as conn:
            conn.execute("PRAGMA busy_timeout=15000;")
            row = conn.execute("SELECT v, expires_at, sha256 FROM astra_kv_cache WHERE k = ?", (key,)).fetchone()
            if row and row[1] > now:
                self._mem[key] = (row[0], row[1], row[2])
                self.hits += 1
                return json.loads(row[0])

        self.misses += 1
        return None

    def sweep(self) -> dict:
        now = int(time.time())
        free_mb = shutil.disk_usage(Path.home()).free // (1024 * 1024)
        for k in [k for k, (_, exp, _) in self._mem.items() if exp <= now]:
            del self._mem[k]

        with sqlite3.connect(str(DB), timeout=15.0) as conn:
            conn.execute("PRAGMA busy_timeout=15000;")
            cur = conn.execute("DELETE FROM astra_kv_cache WHERE expires_at <= ?", (now,))
            expired_deleted = cur.rowcount
            cap = 250 if free_mb < MIN_FREE_MB else MAX_DB_ROWS
            conn.execute(f"""DELETE FROM astra_kv_cache WHERE k NOT IN (
                SELECT k FROM astra_kv_cache ORDER BY updated_at DESC LIMIT {cap}
            )""")
            total_rows = conn.execute("SELECT COUNT(*) FROM astra_kv_cache").fetchone()[0]
            if free_mb < MIN_FREE_MB:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")

        return {
            "status": "CACHE_OK",
            "l1_mem_keys": len(self._mem),
            "l2_wal_keys": total_rows,
            "expired_purged": expired_deleted,
            "redis_6379": "ONLINE" if self._redis_ping() else "STANDBY",
            "free_mb": free_mb,
            "hits": self.hits,
            "misses": self.misses,
        }

def run_cache_cycle() -> dict:
    cache = AstraAutoCache()
    cache.put("mesh:evpn:vni_summary", {"vnis": list((10010, 10020, 50001)), "mtu": 9216}, ttl_sec=7200)
    _ = cache.get("mesh:evpn:vni_summary")
    return cache.sweep()

if __name__ == "__main__":
    print(json.dumps(run_cache_cycle()))
