import json, os, time, urllib.request

BASE = os.path.expanduser("~/projects/GIT-BASH")
VDIR = os.path.join(BASE, ".json_vault")
STATE = os.path.join(VDIR, "api_sync_state.json")

TARGETS = {
    "MCP_KEV_8310": "http://localhost:8310/",
    "SPATIAL_8321": "http://localhost:8321/api/real",
    "OPENROUTER_API": "https://openrouter.ai",
    "ASTRA_DB_CLOUD": "https://datastax.com",
    "WORKSPACE_API": "https://googleapis.com",
    "COINBASE_API": "https://coinbase.com"
}

def probe(url):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ASTRA-V97/1.0"})
        with urllib.request.urlopen(req, timeout=4) as r:
            return {"status": "ONLINE", "code": r.status, "ms": round((time.time() - t0) * 1000)}
    except Exception:
        return {"status": "STANDBY", "code": 0, "ms": -1}

def loop():
    os.makedirs(VDIR, exist_ok=True)
    while True:
        res = {k: probe(u) for k, u in TARGETS.items()}
        online = [v for v in res.values() if v["status"] == "ONLINE"]
        avg_ms = round(sum(v["ms"] for v in online) / max(1, len(online)))
        jsons = len([f for f in os.listdir(VDIR) if f.endswith(".json")])
        payload = {
            "ts": int(time.time()),
            "online": len(online),
            "total": len(TARGETS),
            "avg_ms": avg_ms,
            "jsons": jsons,
            "channels": res
        }
        with open(STATE, "w") as f:
            json.dump(payload, f)
        time.sleep(15)

if __name__ == "__main__":
    loop()
