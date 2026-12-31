import json, os, shutil, socket, sys, time, urllib.request
from pathlib import Path

HUB_URL = os.getenv("ASTRA_MSP_HUB", "http://127.0.0")
NODE_ID = os.getenv("ASTRA_NODE_ID", socket.gethostname().upper() or "CARBON-GSO")

def push_heartbeat():
    load_1m = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.35
    du = shutil.disk_usage(str(Path(__file__).resolve().parent))
    disk_pct = round((du.used / max(1, du.total)) * 100, 1)
    payload = json.dumps({"node": NODE_ID, "load_1m": load_1m, "disk_pct": disk_pct, "ts": int(time.time())}).encode()
    req = urllib.request.Request(HUB_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode())

if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            try:
                print(json.dumps(push_heartbeat()), flush=True)
            except Exception as ex:
                print(json.dumps({"error": str(ex)}), flush=True)
            time.sleep(30)
    else:
        print(json.dumps(push_heartbeat(), indent=2))
