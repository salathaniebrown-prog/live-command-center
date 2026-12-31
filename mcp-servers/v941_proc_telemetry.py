import os, shutil, time, hashlib

def read_mem():
    info = {}
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
    except Exception:
        pass
    tot_gb = round(info.get("MemTotal", 0) / (1024 * 1024), 2)
    avail_gb = round(info.get("MemAvailable", info.get("MemFree", 0)) / (1024 * 1024), 2)
    used_gb = round(max(0.0, tot_gb - avail_gb), 2)
    pct = round((used_gb / tot_gb) * 100, 1) if tot_gb > 0 else 0.0
    return {"total_gb": tot_gb, "used_gb": used_gb, "avail_gb": avail_gb, "used_pct": pct}

def read_cpu():
    cores = os.cpu_count() or 1
    try:
        l1, l5, l15 = os.getloadavg()
    except Exception:
        l1, l5, l15 = 0.0, 0.0, 0.0
    util_pct = round(min(100.0, (l1 / cores) * 100), 1)
    return {"cores": cores, "load_1m": round(l1, 2), "load_5m": round(l5, 2), "util_pct": util_pct}

def read_disk():
    try:
        st = shutil.disk_usage(os.path.expanduser("~"))
        tot = round(st.total / (1024 ** 3), 2)
        used = round(st.used / (1024 ** 3), 2)
        free = round(st.free / (1024 ** 3), 2)
        return {"total_gb": tot, "used_gb": used, "free_gb": free, "used_pct": round((used / tot) * 100, 1) if tot else 0.0}
    except Exception:
        return {"total_gb": 0.0, "used_gb": 0.0, "free_gb": 0.0, "used_pct": 0.0}

def get_live_telemetry():
    mem, cpu, disk = read_mem(), read_cpu(), read_disk()
    raw = f"{time.time()}:{cpu['load_1m']}:{mem['used_gb']}:{disk['used_gb']}".encode()
    merkle = hashlib.sha256(raw).hexdigest()
    return {"mem": mem, "cpu": cpu, "disk": disk, "merkle": merkle, "ts": time.strftime("%H:%M:%S")}
