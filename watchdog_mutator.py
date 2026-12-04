import os

def _alstra_html_ui():
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if os.path.exists(p) else b"<h1>HUD MISSING</h1>"
#!/usr/bin/env python3
import gc
import gzip
import json
import os
import shutil
import signal
import subprocess
import time
import urllib.request
from datetime import datetime, timezone

BASE_DIR = os.path.expanduser("~/live-command-center")
POLICY_FILE = os.path.join(BASE_DIR, "mutator_policy.json")
STATE_LOG = os.path.join(BASE_DIR, "watchdog_mutations.jsonl")
SPINE_URL = "http://127.0.0.1:8088/api/telemetry"

DEFAULT_POLICY = {
    "version": 1,
    "poll_interval_sec": 3.0,
    "ram_warn_pct": 85.0,
    "ram_critical_pct": 92.0,
    "disk_warn_pct": 90.0,
    "max_jsonl_bytes": 2 * 1024 * 1024,
    "managed_daemons": {
        "telemetry_spine": "python3 telemetry_spine_v2.py",
        "ws_streamer": "python3 websocket_telemetry_streamer.py",
        "starlink_bridge": "python3 starlink_spine_bridge.py"
    },
    "mutation_history": []
}

def load_or_init_policy():
    if not os.path.exists(POLICY_FILE):
        save_policy(DEFAULT_POLICY)
        return dict(DEFAULT_POLICY)
    try:
        with open(POLICY_FILE, "r") as f:
            return json.load(f)
    except Exception:
        save_policy(DEFAULT_POLICY)
        return dict(DEFAULT_POLICY)

def save_policy(policy):
    tmp = POLICY_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(policy, f, indent=2)
    os.replace(tmp, POLICY_FILE)

def get_mem_telemetry():
    info = {}
    with open("/proc/meminfo", "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                info[parts[0].rstrip(":")] = int(parts[1])
    total = info.get("MemTotal", 1) / 1024.0
    avail = info.get("MemAvailable", 0) / 1024.0
    used_pct = round(((total - avail) / total) * 100.0, 1)
    return {"total_mib": round(total, 2), "avail_mib": round(avail, 2), "used_pct": used_pct}

def get_disk_telemetry():
    usage = shutil.disk_usage(BASE_DIR)
    used_pct = round((usage.used / usage.total) * 100.0, 1)
    free_gb = round(usage.free / (1024 ** 3), 2)
    return {"used_pct": used_pct, "free_gb": free_gb}

def scan_proc_daemons(managed):
    active = {k: None for k in managed}
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        cmd_path = f"/proc/{entry}/cmdline"
        try:
            with open(cmd_path, "rb") as f:
                cmd = f.read().replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
            for name, signature in managed.items():
                script_name = signature.split()[-1]
                if script_name in cmd and "watchdog_mutator.py" not in cmd:
                    active[name] = int(entry)
        except Exception:
            continue
    return active

def mutate_system(policy, mem, disk, procs):
    mutations = []
    now = datetime.now(timezone.utc).isoformat()

    # 1. Self-Mutate Polling Frequency & GC Aggression under RAM pressure
    if mem["used_pct"] >= policy["ram_critical_pct"]:
        gc.collect()
        if policy["poll_interval_sec"] < 8.0:
            policy["poll_interval_sec"] = 8.0
            mutations.append("MUTATE_CADENCE_THROTTLE_8S_RAM_CRITICAL")
    elif mem["used_pct"] >= policy["ram_warn_pct"]:
        gc.collect()
        if policy["poll_interval_sec"] != 5.0:
            policy["poll_interval_sec"] = 5.0
            mutations.append("MUTATE_CADENCE_ADAPTIVE_5S_RAM_WARN")
    else:
        if policy["poll_interval_sec"] != 3.0:
            policy["poll_interval_sec"] = 3.0
            mutations.append("MUTATE_CADENCE_NOMINAL_3S")

    # 2. Self-Mutate Disk Footprint (compress oversized .jsonl & prune stale .bak/.tmp)
    if disk["used_pct"] >= policy["disk_warn_pct"]:
        for fname in os.listdir(BASE_DIR):
            fpath = os.path.join(BASE_DIR, fname)
            if fname.endswith(".bak") and os.path.isfile(fpath):
                os.remove(fpath)
                mutations.append(f"PURGED_BAK:{fname}")
            elif fname.endswith(".jsonl") and fname != "watchdog_mutations.jsonl":
                if os.path.isfile(fpath) and os.path.getsize(fpath) > policy["max_jsonl_bytes"]:
                    gz_path = f"{fpath}.{int(time.time())}.gz"
                    with open(fpath, "rb") as f_in, gzip.open(gz_path, "wb") as f_out:
                        shutil.copyfileobj(f_in, f_out)
                    open(fpath, "w").close()
                    mutations.append(f"COMPRESSED_LOG:{fname}")

    # 3. Self-Heal Dead Spine Daemons via /proc inspection
    for name, pid in procs.items():
        if pid is None:
            cmd = policy["managed_daemons"][name]
            script_path = os.path.join(BASE_DIR, cmd.split()[-1])
            if os.path.exists(script_path):
                subprocess.Popen(
                    cmd.split(),
                    cwd=BASE_DIR,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )
                mutations.append(f"RESPAWNED_DAEMON:{name}")

    if mutations:
        policy["version"] += 1
        record = {
            "timestamp": now,
            "policy_version": policy["version"],
            "ram_pct": mem["used_pct"],
            "disk_pct": disk["used_pct"],
            "mutations": mutations
        }
        policy["mutation_history"] = (policy["mutation_history"] + [record])[-25:]
        save_policy(policy)
        with open(STATE_LOG, "a") as lf:
            lf.write(json.dumps(record) + "\n")
    return mutations

def push_telemetry(policy, mem, disk, procs, mutations):
    packet = {
        "domain": "watchdog_mutator",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "policy_version": policy["version"],
        "poll_interval_sec": policy["poll_interval_sec"],
        "ram": mem,
        "disk": disk,
        "daemons": procs,
        "recent_mutations": mutations
    }
    req = urllib.request.Request(
        SPINE_URL,
        data=json.dumps(packet).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=1.5):
            pass
    except Exception:
        pass

def main():
    os.chdir(BASE_DIR)
    policy = load_or_init_policy()
    print(f"[WATCHDOG-MUTATOR] Online | Policy v{policy['version']} | /proc + NOSWAP Telemetry Active")
    while True:
        policy = load_or_init_policy()
        mem = get_mem_telemetry()
        disk = get_disk_telemetry()
        procs = scan_proc_daemons(policy["managed_daemons"])
        mutations = mutate_system(policy, mem, disk, procs)
        push_telemetry(policy, mem, disk, procs, mutations)
        if mutations:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Policy v{policy['version']} -> {', '.join(mutations)}")
        time.sleep(policy["poll_interval_sec"])

if __name__ == "__main__":
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)
    main()
