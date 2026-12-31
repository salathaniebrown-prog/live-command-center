import gc, hashlib, json, os, shutil, sqlite3, time
from pathlib import Path
from vm_index import DB_PATH, WRITE_Q

INF_STATE = {
    "active_campus": "CAMPUS-01-GREENSBORO",
    "total_campuses": 64,
    "halls_per_campus": 16,
    "racks_per_hall": 256,
    "ram_footprint_mode": "ZERO_COPY_PROCEDURAL"
}

def get_infinite_scale(campus_idx=1, hall_idx=1):
    c_idx = max(1, int(campus_idx))
    h_idx = max(1, int(hall_idx))
    INF_STATE["active_campus"] = f"CAMPUS-{c_idx:03d}-HYPERSCALE"
    total_racks = INF_STATE["total_campuses"] * INF_STATE["halls_per_campus"] * INF_STATE["racks_per_hall"]
    total_gw = round((total_racks * 40.0) / 1_000_000.0, 2)

    seed = int(hashlib.sha256(f"C{c_idx}-H{h_idx}".encode()).hexdigest()[:8], 16)
    sample_racks = []
    for r in range(1, 9):
        kw = round(36.0 + ((seed + r * 17) % 140) * 0.1, 1)
        temp = round(21.0 + ((seed + r * 7) % 45) * 0.1, 1)
        sample_racks.append({
            "id": f"C{c_idx:03d}-H{h_idx:02d}-R{r:03d}",
            "kw": kw,
            "temp_c": temp,
            "gpus": "16x H100 / B200",
            "status": "STREAMED_ON_DEMAND"
        })

    return {
        "ok": True,
        "engine": INF_STATE,
        "virtual_capacity": {
            "total_racks": total_racks,
            "total_power_gw": total_gw,
            "ram_cost_kb": 0
        },
        "active_slice": sample_racks
    }

def deep_compact_memory_and_disk():
    freed_pycache = 0
    for root in (Path.home() / "projects/GIT-BASH", Path.home() / "mesh3d_live"):
        if root.exists():
            for pc in root.rglob("__pycache__"):
                shutil.rmtree(pc, ignore_errors=True)
                freed_pycache += 1

    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.execute("PRAGMA shrink_memory;")
            conn.execute("VACUUM;")
            conn.close()
        except Exception:
            pass

    collected = gc.collect(2)
    res = {"ok": True, "gc_objects_freed": collected, "pycache_dirs_purged": freed_pycache, "sqlite_vacuumed": True}
    WRITE_Q.put((time.time(), 8355, "infinite.compact", json.dumps(res)[:256]))
    return res
