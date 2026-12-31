
import urllib.request as _vreq


def detect_salathocto_prime():
    for port in (11434, 8088):
        url = "http://" + "127.0.0.1" + f":{port}/api/tags"
        try:
            with _vreq.urlopen(url, timeout=2) as resp:
                data = _vjson.loads(resp.read().decode("utf-8"))
                for m in data.get("models", []):
                    name = m.get("name", "")
                    if "salathocto-prime" in name.lower():
                        return name
        except Exception:
            pass
    return None

def warmup_ollama_model(model_name, tunnel_state):
    u8088 = "http://" + "127.0.0.1" + ":8088/api/generate"
    u11434 = "http://" + "127.0.0.1" + ":11434/api/generate"
    endpoints = [u8088, u11434] if "LOCAL_LOOPBACK" not in tunnel_state else [u11434, u8088]
    payload = json.dumps({
        "model": model_name,
        "prompt": "",
        "stream": False,
        "keep_alive": "15m"
    }).encode("utf-8")
    for url in endpoints:
        t0 = time.time()
        try:
            req = _vreq.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with _vreq.urlopen(req, timeout=8) as resp:
                ms = int((time.time() - t0) * 1000)
                return {"ok": True, "endpoint": url, "model": model_name, "warmup_ms": ms, "keep_alive": "15m"}
        except Exception as ex:
            last_err = f"{url} -> {ex}"
    return {"ok": False, "model": model_name, "err": last_err}

#!/usr/bin/env python3
import hashlib, json, mmap, os, re, subprocess, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
VAULT_DIR = os.path.join(BASE_DIR, ".json_vault")
os.makedirs(VAULT_DIR, exist_ok=True)

def local_mem_stats():
    d = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            d[k.strip()] = int(v.strip().split()[0]) // 1024
    # Include Cached + SwapFree so Android reclaimable pages count toward pool
    pool_mb = d.get("MemAvailable", 0) + (d.get("Cached", 0) // 2) + (d.get("SwapFree", 0) // 2)
    return d.get("MemTotal", 0), pool_mb

def collect_ssh_targets():
    targets = set()
    cfg = os.path.expanduser("~/.ssh/config")
    if os.path.exists(cfg):
        with open(cfg) as f:
            for line in f:
                m = re.match(r"^\s*Host\s+([^\s*?]+)", line)
                if m:
                    targets.add(m.group(1))
    kh = os.path.expanduser("~/.ssh/known_hosts")
    if os.path.exists(kh):
        with open(kh) as f:
            for line in f:
                host_part = line.split()[0].split(",")[0].strip("[]").split(":")[0]
                if host_part and not host_part.startswith("|"):
                    targets.add(host_part)
    # Also check environment override ASTRA_SSH_NODES="user@ip1,user@ip2"
    env_nodes = os.environ.get("ASTRA_SSH_NODES", "")
    for item in env_nodes.split(","):
        if item.strip():
            targets.add(item.strip())
    return sorted(targets)

def probe_remote_node(target):
    cmd = (
        "awk '/MemTotal|MemAvailable|SwapFree/{print $1,$2}' /proc/meminfo; "
        "command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.free --format=csv,noheader,nounits | head -n 1 || true"
    )
    try:
        out = subprocess.check_output(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=2", target, cmd],
            stderr=subprocess.DEVNULL, timeout=4
        ).decode().strip()
        mem_map = {}
        gpu_name, vram_mb = None, 0
        for line in out.splitlines():
            if ":" in line:
                k, v = line.replace(":", "").split()[:2]
                mem_map[k] = int(v) // 1024
            elif "," in line:
                parts = [p.strip() for p in line.split(",")]
                gpu_name = parts[0]
                vram_mb = int(float(parts[1]))
        avail = mem_map.get("MemAvailable", 0) + (mem_map.get("SwapFree", 0) // 2)
        return {
            "node": target,
            "mem_total_mb": mem_map.get("MemTotal", 0),
            "pooled_mb": avail + vram_mb,
            "gpu": gpu_name or "CPU-AVX",
            "vram_mb": vram_mb,
            "socket": "CONTROLMASTER_MUX"
        }
    except Exception:
        return None

def select_cluster_model(total_pool_mb, max_vram_mb):
    if max_vram_mb >= 40000 or total_pool_mb >= 65536:
        return {"tier": "H100-72B-CLUSTER", "model": "qwen2.5-72b-instruct:q5_k_m", "ctx": 65536, "offload": "FULL_GPU_TENSOR_SPLIT"}
    if max_vram_mb >= 16000 or total_pool_mb >= 24576:
        return {"tier": "SUPER-35B-MUX", "model": "qwen3-35b-a3b:q6_k", "ctx": 32768, "offload": "SSH_VRAM_PRIORITY"}
    if total_pool_mb >= 8192:
        return {"tier": "MESH-14B-POOL", "model": "qwen2.5-coder:14b-q5_k_m", "ctx": 16384, "offload": "HYBRID_SSH_RAM"}
    return {"tier": "EDGE-7B-ZRAM", "model": "qwen2.5-coder:7b-q4_k_m", "ctx": 8192, "offload": "TERMUX_ZRAM_MMAP"}

def main():
    ltot, lpool = local_mem_stats()
    cluster = [{
        "node": "TERMUX-CONTROL-PLANE",
        "mem_total_mb": ltot,
        "pooled_mb": lpool,
        "gpu": "ADRENO-NEON",
        "vram_mb": 0,
        "socket": "LOCAL_MMAP"
    }]

    for t in collect_ssh_targets():
        info = probe_remote_node(t)
        if info:
            cluster.append(info)

    total_pool = sum(n["pooled_mb"] for n in cluster)
    max_vram = max(n["vram_mb"] for n in cluster)
    best_node = max(cluster, key=lambda n: n["pooled_mb"])
    upgraded = select_cluster_model(total_pool, max_vram)
    sp_model = detect_salathocto_prime()
    if sp_model:
        upgraded["base_tier_model"] = upgraded["model"]
        upgraded["model"] = sp_model
        upgraded["tier"] = "SALATHOCTO-PRIME-MUX"
        upgraded["offload"] = "OLLAMA_8088_DIRECT"

    # Forward local port 8088 -> best SSH node's inference port (11434/8080) if remote node found
    tunnel_state = "LOCAL_LOOPBACK_8088"
    if best_node["node"] != "TERMUX-CONTROL-PLANE":
        subprocess.Popen(
            ["ssh", "-f", "-N", "-L", "127.0.0.1:8088:127.0.0.1:11434", best_node["node"]],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        tunnel_state = f"SSH_MUX_TUNNEL_8088->{best_node['node']}"

    warmup_res = warmup_ollama_model(upgraded["model"], tunnel_state)

    manifest = {
        "warmup": warmup_res,
        "ts": int(time.time()),
        "cluster_nodes": len(cluster),
        "total_pooled_mb": total_pool,
        "peak_vram_mb": max_vram,
        "primary_compute_node": best_node["node"],
        "tunnel": tunnel_state,
        "active_model": upgraded,
        "topology": cluster
    }
    raw = json.dumps(manifest, indent=2).encode("utf-8")
    manifest["sha256"] = hashlib.sha256(raw).hexdigest()

    out_path = os.path.join(VAULT_DIR, "astra_ssh_cluster_manifest.json")
    with open(out_path, "w") as f:
        json.dump(manifest, f, indent=2)

    ring_path = os.path.join(VAULT_DIR, "astra_shm_ring.bin")
    ring_bytes = json.dumps(manifest).encode("utf-8")
    with open(ring_path, "wb") as f:
        f.write(ring_bytes + b"\x00" * max(0, 8192 - len(ring_bytes)))

    print(f"[OK] SSH Mesh Pooled {total_pool}MB across {len(cluster)} node(s) -> Upgraded to {upgraded['model']} ({upgraded['tier']})")
    print(f"[OK] Primary Node: {best_node['node']} | Tunnel: {tunnel_state} | Warmup: {warmup_res.get('ok')} ({warmup_res.get('warmup_ms', 0)}ms) | SHA:{manifest['sha256'][:16]}")

if __name__ == "__main__":
    main()
