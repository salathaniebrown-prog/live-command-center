import json
import os
import sqlite3
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Optional

DEFAULT_CACHE_DIR = Path(os.environ.get("ASTRA_CACHE_DIR", Path.home() / ".cache/astra"))
DEFAULT_MEM_BYTES = int(os.environ.get("ASTRA_CACHE_MEM_BYTES", 32 * 1024 * 1024))   # 32 MB default hot cap for Termux
DEFAULT_DISK_BYTES = int(os.environ.get("ASTRA_CACHE_DISK_BYTES", 256 * 1024 * 1024)) # 256 MB warm disk cap


class TieredCache:
    """Thread-safe LRU+TTL memory cache backed by a size-capped SQLite store + SWR refresh."""

    def __init__(
        self,
        namespace: str = "default",
        cache_dir: Path = DEFAULT_CACHE_DIR,
        max_mem_bytes: int = DEFAULT_MEM_BYTES,
        max_disk_bytes: int = DEFAULT_DISK_BYTES,
        default_ttl: float = 15.0,
        stale_ttl: float = 120.0,
    ) -> None:
        self.namespace = namespace
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.cache_dir / f"{namespace}.sqlite3"
        self.max_mem_bytes = max(65536, int(max_mem_bytes))
        self.max_disk_bytes = max(262144, int(max_disk_bytes))
        self.default_ttl = float(default_ttl)
        self.stale_ttl = float(stale_ttl)

        self._lock = threading.RLock()
        self._refreshing: set[str] = set()
        self._mem: OrderedDict[str, tuple[float, float, bytes, int]] = OrderedDict()
        self._mem_bytes = 0
        self.stats = {
            "mem_hits": 0,
            "disk_hits": 0,
            "stale_hits": 0,
            "misses": 0,
            "evictions": 0,
            "writes": 0,
        }
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA temp_store=MEMORY;")
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    k TEXT PRIMARY KEY,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    stale_until REAL NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    payload BLOB NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_entries_created ON entries(created_at);")

    @staticmethod
    def _serialize(value: Any) -> bytes:
        return json.dumps(value, separators=(",", ":"), default=str).encode("utf-8")

    @staticmethod
    def _deserialize(raw: bytes) -> Any:
        return json.loads(raw.decode("utf-8"))

    def _evict_mem_locked(self, incoming_bytes: int) -> None:
        target = max(0, self.max_mem_bytes - incoming_bytes)
        while self._mem and self._mem_bytes > target:
            _, (_, _, _, sz) = self._mem.popitem(last=False)
            self._mem_bytes = max(0, self._mem_bytes - sz)
            self.stats["evictions"] += 1

    def _evict_disk_locked(self, conn: sqlite3.Connection, incoming_bytes: int) -> None:
        row = conn.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM entries").fetchone()
        total = int(row[0] or 0) + incoming_bytes
        if total <= self.max_disk_bytes:
            return
        rows = conn.execute(
            "SELECT k, size_bytes FROM entries ORDER BY created_at ASC"
        ).fetchall()
        for k, sz in rows:
            if total <= self.max_disk_bytes:
                break
            conn.execute("DELETE FROM entries WHERE k = ?", (k,))
            total -= int(sz or 0)
            self.stats["evictions"] += 1

    def set(self, key: str, value: Any, ttl: Optional[float] = None, stale_ttl: Optional[float] = None) -> None:
        now = time.time()
        eff_ttl = self.default_ttl if ttl is None else float(ttl)
        eff_stale = self.stale_ttl if stale_ttl is None else float(stale_ttl)
        expires_at = now + max(0.0, eff_ttl)
        stale_until = expires_at + max(0.0, eff_stale)
        raw = self._serialize(value)
        sz = len(raw)

        with self._lock:
            if key in self._mem:
                _, _, _, old_sz = self._mem.pop(key)
                self._mem_bytes = max(0, self._mem_bytes - old_sz)
            self._evict_mem_locked(sz)
            self._mem[key] = (expires_at, stale_until, raw, sz)
            self._mem.move_to_end(key)
            self._mem_bytes += sz

            with self._conn() as conn:
                self._evict_disk_locked(conn, sz)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO entries(k, created_at, expires_at, stale_until, size_bytes, payload)
                    VALUES(?, ?, ?, ?, ?, ?)
                    """,
                    (key, now, expires_at, stale_until, sz, sqlite3.Binary(raw)),
                )
            self.stats["writes"] += 1

    def _promote_mem_locked(self, key: str, expires_at: float, stale_until: float, raw: bytes) -> None:
        sz = len(raw)
        if key in self._mem:
            _, _, _, old_sz = self._mem.pop(key)
            self._mem_bytes = max(0, self._mem_bytes - old_sz)
        self._evict_mem_locked(sz)
        self._mem[key] = (expires_at, stale_until, raw, sz)
        self._mem.move_to_end(key)
        self._mem_bytes += sz

    def _trigger_refresh(self, key: str, producer: Callable[[], Any], ttl: Optional[float], stale_ttl: Optional[float]) -> None:
        with self._lock:
            if key in self._refreshing:
                return
            self._refreshing.add(key)

        def _worker() -> None:
            try:
                val = producer()
                self.set(key, val, ttl=ttl, stale_ttl=stale_ttl)
            except Exception:
                pass
            finally:
                with self._lock:
                    self._refreshing.discard(key)

        threading.Thread(target=_worker, daemon=True).start()

    def get_or_compute(
        self,
        key: str,
        producer: Callable[[], Any],
        ttl: Optional[float] = None,
        stale_ttl: Optional[float] = None,
        timeout_budget: Optional[float] = None,
    ) -> Any:
        now = time.time()
        stale_candidate: Optional[Any] = None

        with self._lock:
            if key in self._mem:
                exp, st_until, raw, _ = self._mem[key]
                self._mem.move_to_end(key)
                if now < exp:
                    self.stats["mem_hits"] += 1
                    return self._deserialize(raw)
                if now < st_until:
                    stale_candidate = self._deserialize(raw)

        if stale_candidate is None:
            with self._conn() as conn:
                row = conn.execute(
                    "SELECT expires_at, stale_until, payload FROM entries WHERE k = ?",
                    (key,),
                ).fetchone()
            if row is not None:
                exp, st_until, blob = float(row[0]), float(row[1]), bytes(row[2])
                if now < exp:
                    with self._lock:
                        self._promote_mem_locked(key, exp, st_until, blob)
                        self.stats["disk_hits"] += 1
                    return self._deserialize(blob)
                if now < st_until:
                    stale_candidate = self._deserialize(blob)

        if stale_candidate is not None:
            with self._lock:
                self.stats["stale_hits"] += 1
            self._trigger_refresh(key, producer, ttl, stale_ttl)
            return stale_candidate

        with self._lock:
            self.stats["misses"] += 1

        if timeout_budget is not None and timeout_budget > 0:
            result_box: list[Any] = []
            err_box: list[BaseException] = []

            def _run() -> None:
                try:
                    result_box.append(producer())
                except BaseException as exc:
                    err_box.append(exc)

            th = threading.Thread(target=_run, daemon=True)
            th.start()
            th.join(timeout=timeout_budget)
            if th.is_alive():
                # Kick background completion so cache warms up without stalling caller
                self._trigger_refresh(key, producer, ttl, stale_ttl)
                return {"_cache_warming": True, "key": key}
            if err_box:
                raise err_box[0]
            val = result_box[0]
        else:
            val = producer()

        self.set(key, val, ttl=ttl, stale_ttl=stale_ttl)
        return val

    def info(self) -> dict[str, Any]:
        with self._conn() as conn:
            row = conn.execute("SELECT COUNT(*), COALESCE(SUM(size_bytes), 0) FROM entries").fetchone()
            disk_count, disk_bytes = int(row[0] or 0), int(row[1] or 0)
        with self._lock:
            return {
                "namespace": self.namespace,
                "mem_entries": len(self._mem),
                "mem_bytes": self._mem_bytes,
                "mem_cap_bytes": self.max_mem_bytes,
                "disk_entries": disk_count,
                "disk_bytes": disk_bytes,
                "disk_cap_bytes": self.max_disk_bytes,
                "db_path": str(self.db_path),
                "stats": dict(self.stats),
            }


def _cli() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    c = TieredCache(namespace=os.environ.get("ASTRA_CACHE_NS", "astra_mesh"))
    if cmd == "info":
        print(json.dumps(c.info(), indent=2))
    elif cmd == "bench":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 500
        payload_sz = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
        blob = "x" * payload_sz
        t0 = time.monotonic()
        for i in range(n):
            c.set(f"k:{i % 128}", {"idx": i, "data": blob}, ttl=60.0)
        t_write = time.monotonic() - t0
        t1 = time.monotonic()
        for i in range(n * 4):
            c.get_or_compute(f"k:{i % 128}", lambda i=i: {"idx": i, "data": blob}, ttl=60.0)
        t_read = time.monotonic() - t1
        print(json.dumps({
            "writes": n,
            "write_sec": round(t_write, 4),
            "reads": n * 4,
            "read_sec": round(t_read, 4),
            "info": c.info(),
        }, indent=2))
    elif cmd == "clear":
        with c._lock:
            c._mem.clear()
            c._mem_bytes = 0
            with c._conn() as conn:
                conn.execute("DELETE FROM entries")
        print(json.dumps({"cleared": True, "info": c.info()}, indent=2))
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
