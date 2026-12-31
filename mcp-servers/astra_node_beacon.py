#!/usr/bin/env python3
"""Drop-in 5s GPU/CPU telemetry sender for supercomputer nodes -> Termux 8321/18321."""
import json, os, socket, subprocess, sys, time, urllib.request

NODE_NAME = os.environ.get("ASTRA_NODE", socket.gethostname())
TARGET_URL = os.environ.get("ASTRA_INGEST_URL", "http://" + "127.0.0.1:8321/api/telemetry/ingest")
INTERVAL = float(os.environ.get("ASTRA_INTERVAL", "5"))

def read_cpu_mem():
    ld1, ld5, ld15 = os.getloadavg() if hasattr(os, "getloadavg") else (0.0, 0.0, 0.0)
    mem = {}
    if os.path.exists("/proc/meminfo"):
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split()[0]) // 1024
    tot = mem.get("MemTotal", 0)
    avail = mem.get("MemAvailable", 0)
    used_pct = round(((tot - avail) / tot) * 100, 1) if tot else 0.0
    return {"load_1m": round(ld1, 2), "load_5m": round(ld5, 2), "mem_total_mb": tot, "mem_used_pct": used_pct}

def read_gpus():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL, timeout=3
        ).decode().strip()
        gpus = []
        for row in out.splitlines():
            p = [x.strip() for x in row.split(",")]
            if len(p) >= 6:
                gpus.append({
                    "id": int(p[0]), "name": p[1],
                    "util_pct": float(p[2]), "vram_used_mb": int(float(p[3])),
                    "vram_total_mb": int(float(p[4])), "temp_c": int(float(p[5]))
                })
        return gpus
    except Exception:
        return []

def send_once():
    payload = {
        "node": NODE_NAME,
        "ts": int(time.time()),
        "cpu_mem": read_cpu_mem(),
        "gpus": read_gpus()
    }
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(TARGET_URL, data=raw, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=4) as resp:
        return resp.read().decode("utf-8")

if __name__ == "__main__":
    if "--once" in sys.argv:
        print(send_once())
        sys.exit(0)
    while True:
        try:
            send_once()
        except Exception as e:
            print(f"[WARN] {NODE_NAME} ingest retry: {e}", file=sys.stderr)
        time.sleep(INTERVAL)
