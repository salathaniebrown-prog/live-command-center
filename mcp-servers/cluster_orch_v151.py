from concurrent.futures import ThreadPoolExecutor
import json, os, time, urllib.parse, urllib.request

BASE = os.path.expanduser("~/projects/GIT-BASH")
PEERS_FILE = os.path.join(BASE, ".json_vault", "cluster_peers.json")
os.makedirs(os.path.dirname(PEERS_FILE), exist_ok=True)

DEFAULT_PEERS = {
    "GREENSBORO_NOC": {"url": "http://localhost:8321", "role": "MASTER_TERMUX_NOC", "transport": "LOCALHOST"},
    "CARBON_GSO": {"url": "http://localhost:8310", "role": "MCP_COMPUTE_RELAY", "transport": "LOCAL_MUX"},
    "ALSTRA_SF": {"url": "http://localhost:8088", "role": "RW_ROUTER_EDGE", "transport": "LOCAL_MUX"},
    "HYDRO_TYO": {"url": "http://localhost:8090", "role": "GATEWAY_ORIN_NODE", "transport": "LAN_TAILSCALE_READY"},
    "NEON_LON": {"url": "http://localhost:8322", "role": "SWARM_CONSENSUS_BUS", "transport": "WS_BRIDGE"}
}

def load_peers():
    if not os.path.isfile(PEERS_FILE):
        with open(PEERS_FILE, "w") as f:
            json.dump(DEFAULT_PEERS, f, indent=2)
        return dict(DEFAULT_PEERS)
    try:
        with open(PEERS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return dict(DEFAULT_PEERS)

def register_peer(node_id, url, role="REMOTE_JETSON_LINUX", transport="TAILSCALE_LAN"):
    peers = load_peers()
    nid = str(node_id).strip().upper()
    if nid and url.startswith("http"):
        peers[nid] = {"url": url.rstrip("/"), "role": role, "transport": transport}
        with open(PEERS_FILE, "w") as f:
            json.dump(peers, f, indent=2)
    return peers

def _probe_single(item):
    nid, meta = item
    url = meta["url"]
    t0 = time.time()
    try:
        target = url + ("/api/aos_backhaul" if ":8321" in url else "/")
        with urllib.request.urlopen(target, timeout=0.25) as resp:
            code = resp.getcode()
        ms = int((time.time() - t0) * 1000)
        return dict(node=nid, url=url, role=meta["role"], transport=meta["transport"], state="ONLINE", http=code, rtt_ms=ms)
    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        return dict(node=nid, url=url, role=meta["role"], transport=meta["transport"], state="STANDBY", http=0, rtt_ms=ms, err=str(e)[:48])

def fanout_cluster(rpc_method=None, prompt_text=""):
    peers = load_peers()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_probe_single, peers.items()))
    online_cnt = sum(1 for r in results if r["state"] == "ONLINE")
    return dict(
        version="v151",
        cluster_online=f"{online_cnt}/{len(results)}",
        peers_file=PEERS_FILE,
        nodes=results
    )
