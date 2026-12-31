#!/data/data/com.termux/files/usr/bin/python3
import json, pathlib, socket, time, urllib.request

REPO = pathlib.Path.home() / "projects/GIT-BASH"
OUT = REPO / "grafana/cluster_30node_mesh.json"
PORTS = [8355, 8350, 8340, 8335, 8330, 8325, 8321, 8310]

def get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "192.168.1.68"
    finally:
        s.close()

def probe_local_ports():
    res = {}
    for pt in PORTS:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            res[str(pt)] = (s.connect_ex(("127.0.0.1", pt)) == 0)
    return res

if __name__ == "__main__":
    while True:
        lan_ip = get_lan_ip()
        local_ports = probe_local_ports()
        endpoints = {p: f"http://{lan_ip}:{p}" for p, up in local_ports.items() if up}
        manifest = {
            "ts": time.time(),
            "master_lan_ip": lan_ip,
            "cluster_nodes": 30,
            "ports_online": f"{len(endpoints)}/{len(PORTS)}",
            "lan_urls": endpoints
        }
        OUT.write_text(json.dumps(manifest, indent=2))
        time.sleep(4)
