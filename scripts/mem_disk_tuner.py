import os, gc, glob, json, time, shutil, sqlite3

PREFIX = os.getenv("PREFIX", "/data/data/com.termux/files/usr")

def get_mem_disk_stats():
    mem = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    mem[k.strip()] = int(v.strip().split()[0]) // 1024
    except Exception:
        pass
    total_mb = mem.get("MemTotal", 0)
    avail_mb = mem.get("MemAvailable", 0)
    used_mb = max(0, total_mb - avail_mb)
    swap_used_mb = max(0, mem.get("SwapTotal", 0) - mem.get("SwapFree", 0))
    du = shutil.disk_usage(PREFIX)
    return {
        "ts": int(time.time()),
        "ram_used_mb": used_mb,
        "ram_total_mb": total_mb,
        "ram_pct": round((used_mb / total_mb) * 100, 1) if total_mb else 0.0,
        "zram_used_mb": swap_used_mb,
        "disk_free_gb": round(du.free / (1024 ** 3), 2),
        "disk_total_gb": round(du.total / (1024 ** 3), 2),
        "disk_pct": round((du.used / du.total) * 100, 1) if du.total else 0.0
    }

def tune_now():
    gc.collect()
    reclaimed_logs = 0
    for p in glob.glob(os.path.join(PREFIX, "tmp", "*.log")):
        try:
            if os.path.getsize(p) > 512 * 1024:
                with open(p, "w") as f:
                    f.truncate(0)
                reclaimed_logs += 1
        except Exception:
            pass

    wal_compacted = 0
    for db in glob.glob(os.path.expanduser("~/**/*.db"), recursive=True):
        if os.path.exists(db + "-wal"):
            try:
                conn = sqlite3.connect(db, timeout=1.0)
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.close()
                wal_compacted += 1
            except Exception:
                pass

    stats = get_mem_disk_stats()
    stats["logs_truncated"] = reclaimed_logs
    stats["sqlite_wal_compacted"] = wal_compacted
    return stats

if __name__ == "__main__":
    print(json.dumps(tune_now(), indent=2))
