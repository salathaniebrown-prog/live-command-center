#!/usr/bin/env python3
import hashlib, json, mmap, os, re, subprocess, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
VAULT_DIR = os.path.join(BASE_DIR, ".json_vault")
os.makedirs(VAULT_DIR, exist_ok=True)

def get_local_mem_mb():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            info[k.strip()] = int(v.strip().split()[0]) // 1024
    return info.get("MemTotal", 0), info.get("MemAvailable", 0)

def discover_ssh_hosts():
    cfg = os.path.expanduser("~/.ssh/config")
    hosts = []
    if os.path.exists(cfg):
        with open(cfg) as f:
            for line in f:
                m = re.match(r"^\s*Host\s+([^\s*]+)", line)
                if m:
                    hosts.append(m.group(1))
    return hosts

def probe_ssh_mem(host):
    try:
        out = subprocess.check_output(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=2", host,
             "awk '/MemTotal|MemAvailable/{print $1,$2}' /proc/meminfo"],
            stderr=subprocess.DEVNULL, timeout=4
        ).decode()
        vals = dict(line.replace(":", "").split() for line in out.strip().splitlines())
        return int(vals.get("MemTotal", 0)) // 1024, int(vals.get("MemAvailable", 0)) // 1024
    except Exception:
        return None

def select_model_tier(avail_mb):
    if avail_mb >= 24576:
        return {"tier": "ULTRA-35B", "model": "qwen3-35b-a3b:q6_k", "ctx": 32768, "hdc_dim": 10240}
    elif avail_mb >= 10240:
        return {"tier": "PRO-14B", "model": "qwen2.5-coder:14b-q5_k_m", "ctx": 16384, "hdc_dim": 10240}
    elif avail_mb >= 4096:
        return {"tier": "EDGE-7B", "model": "qwen2.5-coder:7b-q4_k_m", "ctx": 8192, "hdc_dim": 4096}
    return {"tier": "MICRO-3B", "model": "qwen2.5:3b-q4_0", "ctx": 4096, "hdc_dim": 2048}

def write_shm_ring(payload_bytes):
    ring_path = os.path.join(VAULT_DIR, "astra_shm_ring.bin")
    size = max(4096, len(payload_bytes) + 64)
    with open(ring_path, "wb") as f:
        f.write(b"\x00" * size)
    with open(ring_path, "r+b") as f:
        mm = mmap.mmap(f.fileno(), size)
        mm[:len(payload_bytes)] = payload_bytes
        mm.flush()
        mm.close()

def main():
    tot_mb, avail_mb = get_local_mem_mb()
    nodes = [{
        "node": "LOCAL-TERMUX-CORE",
        "mem_total_mb": tot_mb,
        "mem_avail_mb": avail_mb,
        "upgrade": select_model_tier(avail_mb),
        "status": "ACTIVE"
    }]

    for h in discover_ssh_hosts():
        res = probe_ssh_mem(h)
        if res:
            htot, havail = res
            nodes.append({
                "node": h,
                "mem_total_mb": htot,
                "mem_avail_mb": havail,
                "upgrade": select_model_tier(havail),
                "status": "SSH_SYNCED"
            })

    manifest = {
        "ts": int(time.time()),
        "bus": "10K-BIT-HDC-MMAP-RING",
        "nodes_upgraded": len(nodes),
        "topology": nodes
    }
    raw = json.dumps(manifest, indent=2).encode("utf-8")
    manifest["sha256"] = hashlib.sha256(raw).hexdigest()

    out_json = os.path.join(VAULT_DIR, "astra_memory_model_manifest.json")
    with open(out_json, "w") as f:
        json.dump(manifest, f, indent=2)
    write_shm_ring(json.dumps(manifest).encode("utf-8"))
    print(f"[OK] Upgraded {len(nodes)} node(s) by live RAM -> {nodes[0]['upgrade']['model']} ({avail_mb}MB avail)")
    print(f"[OK] Manifest sealed in .json_vault/astra_memory_model_manifest.json [SHA:{manifest['sha256'][:16]}]")

if __name__ == "__main__":
    main()
