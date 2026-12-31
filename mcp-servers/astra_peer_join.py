#!/usr/bin/env python3
import os, sys, json, time, socket, threading, urllib.request

UDP_PORT = 8329
NODE_NAME = sys.argv[1] if len(sys.argv) > 1 else f"NODE-{socket.gethostname()}"
state = {"master_ip": None, "hud_url": None, "last_master_seen": 0}

def get_local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.43.1", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"

def get_free_ram():
    try:
        with open("/proc/meminfo") as f:
            for ln in f:
                if ln.startswith("MemAvailable:"):
                    return int(ln.split()[1]) // 1024
    except Exception:
        pass
    return 0

def listen_master():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", UDP_PORT))
    while True:
        try:
            data, addr = sock.recvfrom(1024)
            msg = json.loads(data.decode("utf-8"))
            if msg.get("hud"):
                if state["master_ip"] != addr[0]:
                    print(f"[LINKED] Master Hotspot found at {addr[0]} -> {msg['hud']}")
                state["master_ip"] = addr[0]
                state["hud_url"] = msg["hud"]
                state["last_master_seen"] = time.time()
        except Exception:
            pass

def beacon_loop():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
        my_ip = get_local_ip()
        pkt = json.dumps({
            "node": NODE_NAME,
            "ip": my_ip,
            "ram_mb": get_free_ram(),
            "hud": f"http://{my_ip}:8321",
            "ts": round(time.time(), 1)
        }).encode("utf-8")
        try:
            sock.sendto(pkt, ("255.255.255.255", UDP_PORT))
            if state["master_ip"]:
                sock.sendto(pkt, (state["master_ip"], UDP_PORT))
        except Exception:
            pass
        if state["master_ip"] and (time.time() - state["last_master_seen"] > 20):
            print("[HEALING] Re-scanning for Master Hotspot...")
            state["master_ip"] = None
        time.sleep(5)

if __name__ == "__main__":
    print(f"[ASTRA PEER] {NODE_NAME} listening on UDP {UDP_PORT} for Master Hotspot...")
    threading.Thread(target=listen_master, daemon=True).start()
    beacon_loop()
