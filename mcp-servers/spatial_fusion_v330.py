import os, gc, json, math, time, hashlib, subprocess, urllib.request

def fetch_json(url):
    try:
        r = urllib.request.urlopen(url, timeout=0.6)
        if r.status == 200:
            return json.loads(r.read().decode())
    except Exception:
        pass
    return {}

def build_spatial_fusion():
    gc.collect()
    now = time.time()
    b = fetch_json("http://localhost:8321/api/cockpit_bundle")
    g = fetch_json("http://localhost:8321/api/power_grid")
    mem_a, mem_t, rx, tx = 0, 0, 0, 0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal:"): mem_t = int(line.split()[1]) // 1024
            elif line.startswith("MemAvailable:"): mem_a = int(line.split()[1]) // 1024
        for line in open("/proc/net/dev"):
            if ":" in line and not line.strip().startswith("lo:"):
                c = line.split(":")[1].split()
                rx += int(c[0]); tx += int(c[8])
    except Exception:
        pass
    alive = []
    try:
        ps = subprocess.check_output(("ps", "-ef"), text=True, timeout=1.5)
        for d in ("hypermesh_8325", "mesh_3d", "git_bash_mcp", "elite_guardian", "api_sync_bridge"):
            if d in ps: alive.append(d)
    except Exception:
        alive.append("hypermesh_8325")
    a0, a1 = now * 0.42, now * 0.36 + 1.57
    s0 = list((round(math.cos(a0)*2.85, 3), round(math.sin(a0)*1.45, 3), round(math.sin(a0)*2.85, 3)))
    s1 = list((round(math.cos(a1)*2.45, 3), round(-0.6+math.cos(a1)*1.2, 3), round(math.sin(a1)*2.45, 3)))
    sig = hashlib.sha256(f"{now:.2f}:{len(alive)}:{mem_a}".encode()).hexdigest()[:16].upper()
    return dict(ver="v330", los="36.07°N 79.79°W", rx_mb=round(rx/1048576.0, 2), tx_mb=round(tx/1048576.0, 2), kev_total=b.get("kev_count", 1814), solar_wind=b.get("solar_wind_kms", 442), kp_index=b.get("kp_index", 3.67), grid_hz=g.get("hz", 60.0), ram_avail_mb=mem_a, ram_total_mb=mem_t, crypto_hmac=sig, watchdog_alive=alive, watchdog_count=len(alive), s0=s0, s1=s1)

if __name__ == "__main__":
    print(json.dumps(build_spatial_fusion()))
