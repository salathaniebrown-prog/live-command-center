import os, gc, json, time, urllib.request

def read_real_hardware():
    gc.collect()
    mem_total, mem_avail = 0, 0
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    mem_avail = int(line.split()[1]) // 1024
    except Exception:
        pass

    load_1m = 0.0
    try:
        with open("/proc/loadavg") as f:
            load_1m = float(f.read().split()[0])
    except Exception:
        pass

    temp_c = 0.0
    for z in ("/sys/class/thermal/thermal_zone0/temp", "/sys/class/thermal/thermal_zone1/temp"):
        try:
            with open(z) as f:
                raw = float(f.read().strip())
                temp_c = round(raw / 1000.0 if raw > 200 else raw, 1)
                if temp_c > 0:
                    break
        except Exception:
            pass

    grid_hz = None
    try:
        r = urllib.request.urlopen("http://localhost:8321/api/power_grid", timeout=0.6)
        if r.status == 200:
            g = json.loads(r.read().decode())
            grid_hz = g.get("hz")
    except Exception:
        pass

    return dict(
        ver="v324",
        source="REAL_SYSFS_PROC_LOCAL",
        ram_avail_mb=mem_avail,
        ram_total_mb=mem_total,
        cpu_load_1m=load_1m,
        soc_temp_c=temp_c,
        grid_hz=grid_hz,
        ts=time.time()
    )

if __name__ == "__main__":
    print(json.dumps(read_real_hardware()))
