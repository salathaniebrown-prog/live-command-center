import ctypes, gc, subprocess, time
from pathlib import Path

TARGETS = ("salathanie-gw-8090", "alstra-full-cockpit", "cloudflared")
MAX_RAM_PCT = 80.0

def ram_pct():
    mem = dict()
    for ln in Path("/proc/meminfo").read_text().splitlines():
        k, v = ln.split(":", 1)
        mem[k.strip()] = int(v.strip().split()[0])
    tot = max(1, mem.get("MemTotal", 1))
    avail = mem.get("MemAvailable", 0)
    return round((1.0 - (avail / tot)) * 100.0, 1), round(avail / 1024.0, 1)

def trim():
    gc.collect()
    try: ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception: pass

def step_boot():
    trim()
    for app in TARGETS:
        used, free_mb = ram_pct()
        if used >= MAX_RAM_PCT:
            print(f"[HALT] RAM={used}% ({free_mb}MB free) >= {MAX_RAM_PCT}% ceiling — skipping {app}")
            break
        subprocess.run(["pm2", "restart", app, "--max-memory-restart", "180M", "--update-env"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2.5)
        trim()
        used_after, free_after = ram_pct()
        print(f"[BOOT] {app} -> RAM={used_after}% ({free_after}MB free)")

if __name__ == "__main__":
    step_boot()
