import os, json, time, socket, threading, pathlib

DIR = pathlib.Path.home() / "projects/GIT-BASH"
VAULT = DIR / "json_vault"
VAULT.mkdir(parents=True, exist_ok=True)
PEERS_FILE = VAULT / "hotspot_peers.json"
UDP_PORT = 8329

def get_lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.43.1", 80))
            return s.getsockname()[0]
    except Exception:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"

def load_peers():
    if PEERS_FILE.exists():
        try:
            return json.loads(PEERS_FILE.read_text())
        except Exception:
            pass
    return {}

def save_peers(peers):
    PEERS_FILE.write_text(json.dumps(peers, indent=2))

def broadcaster():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
        ip = get_lan_ip()
        msg = json.dumps({
            "node": socket.gethostname(),
            "ip": ip,
            "hud": f"http://{ip}:8321",
            "api": f"http://{ip}:8323",
            "moe": f"http://{ip}:8310",
            "ts": round(time.time(), 1)
        }).encode("utf-8")
        try:
            sock.sendto(msg, ("255.255.255.255", UDP_PORT))
        except Exception:
            pass
        peers = load_peers()
        now = time.time()
        peers[ip] = {"node": "MASTER_HOTSPOT", "ip": ip, "last_seen": now, "status": "ONLINE"}
        for k, v in list(peers.items()):
            if now - v.get("last_seen", 0) > 30:
                v["status"] = "HEALING"
        save_peers(peers)
        time.sleep(5)

def listener():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", UDP_PORT))
    while True:
        try:
            data, addr = sock.recvfrom(1024)
            info = json.loads(data.decode("utf-8"))
            peers = load_peers()
            peers[addr[0]] = {
                "node": info.get("node", addr[0]),
                "ip": addr[0],
                "hud": info.get("hud", ""),
                "last_seen": time.time(),
                "status": "LINKED"
            }
            save_peers(peers)
        except Exception:
            pass

if __name__ == "__main__":
    threading.Thread(target=listener, daemon=True).start()
    broadcaster()
