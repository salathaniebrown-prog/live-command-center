import os, gc, json, time, subprocess

def get_all_real_data():
    gc.collect()
    mem_avail, mem_total = 0, 0
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    mem_avail = int(line.split()[1]) // 1024
    except Exception:
        pass

    rx_bytes, tx_bytes, iface = 0, 0, "wlan0"
    try:
        with open("/proc/net/dev") as f:
            for line in f:
                if ":" in line and not line.strip().startswith("lo:"):
                    p = line.split(":")
                    iface = p[0].strip()
                    c = p[1].split()
                    rx_bytes += int(c[0])
                    tx_bytes += int(c[8])
    except Exception:
        pass

    load_1m = 0.0
    try:
        with open("/proc/loadavg") as f:
            load_1m = float(f.read().split()[0])
    except Exception:
        pass

    daemons = ("hypermesh_8325.py", "mesh_3d.py", "git_bash_mcp.py", "elite_guardian.py")
    alive = []
    try:
        ps_out = subprocess.check_output(("ps", "-ef"), text=True, timeout=1.5)
        for d in daemons:
            if d in ps_out:
                alive.append(d.replace(".py", ""))
    except Exception:
        alive.append("hypermesh_8325")

    return dict(
        ver="v326",
        iface=iface,
        rx_mb=round(rx_bytes / 1048576.0, 2),
        tx_mb=round(tx_bytes / 1048576.0, 2),
        ram_avail_mb=mem_avail,
        ram_total_mb=mem_total,
        cpu_load=load_1m,
        watchdog_alive=alive,
        watchdog_count=len(alive),
        ts=time.time()
    )

if __name__ == "__main__":
    print(json.dumps(get_all_real_data()))
