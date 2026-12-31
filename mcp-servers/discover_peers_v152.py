from concurrent.futures import ThreadPoolExecutor
import json, os, re, shutil, socket, subprocess, urllib.request
from cluster_orch_v151 import load_peers, register_peer

def _probe_candidate(ip_port):
    ip, port = ip_port
    try:
        s = socket.create_connection((ip, port), timeout=0.35)
        s.close()
        return f"http://{ip}:{port}"
    except Exception:
        return None

def discover_network_peers():
    candidates = []
    discovered = []

    if shutil.which("tailscale"):
        try:
            out = subprocess.check_output(["tailscale", "status", "--json"], text=True, timeout=3)
            ts_data = json.loads(out)
            for peer in (ts_data.get("Peer") or {}).values():
                ips = peer.get("TailscaleIPs") or []
                host = re.sub(r"[^a-zA-Z0-9_-]", "_", str(peer.get("HostName", "TS_NODE"))).upper()
                for ip in ips:
                    if ":" not in ip:
                        candidates.append((ip, 8321, host, "TAILSCALE"))
        except Exception:
            pass

    try:
        arp_out = subprocess.check_output(["ip", "neigh"], text=True, timeout=2)
        for line in arp_out.splitlines():
            m = re.match(r"^(\d+\.\d+\.\d+\.\d+)\s+.*lladdr", line)
            if m:
                ip = m.group(1)
                tag = "LAN_" + ip.split(".")[-1]
                candidates.append((ip, 8321, tag, "LOCAL_LAN"))
    except Exception:
        pass

    seen = set()
    unique_cands = []
    for ip, port, label, proto in candidates:
        if (ip, port) not in seen:
            seen.add((ip, port))
            unique_cands.append((ip, port, label, proto))

    if unique_cands:
        with ThreadPoolExecutor(max_workers=12) as pool:
            hits = list(pool.map(lambda c: _probe_candidate((c[0], c[1])), unique_cands))
        for idx, url in enumerate(hits):
            if url:
                _, _, label, proto = unique_cands[idx]
                register_peer(label, url, role="AUTO_DISCOVERED_PEER", transport=proto)
                discovered.append(dict(node=label, url=url, transport=proto))

    return dict(
        version="v152",
        scanned_candidates=len(unique_cands),
        newly_discovered=discovered,
        total_registered=len(load_peers())
    )
