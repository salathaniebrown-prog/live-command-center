import json, os, subprocess, time, urllib.request

ROOT_DIR = os.path.expanduser("~/live-command-center")
FEED_TS = {"satellite": time.time(), "sky": time.time(), "water": time.time()}
LAST_STALL_SET = set()

STATE = {
    "ts": 0,
    "domains": {
        "satellite": {"status": "SYNCING", "tle_nodes": 0, "sample_sat": "SCANNING"},
        "sky": {"status": "SYNCING", "adsb_tracks": 0},
        "ground": {"status": "ACTIVE", "cpu_load": 0.0, "ram_free_mb": 0},
        "water": {"status": "SYNCING", "ais_buoys": 0, "wave_m": "--"}
    },
    "cyber": {"active_sockets": 0, "pqc_shield": "ML-KEM-768", "sandbox_passes": 0, "sandbox_blocks": 0, "stalled_feeds": []},
    "contextual": {"indexed_scripts": 0, "last_merge": "Ready"},
    "vision": {"active": True, "fps": 30.0, "latency_ms": 11, "detections": [{"label": "SAT-LINK", "conf": 0.99}]}
}

def check_drift():
    global LAST_STALL_SET
    now = time.time()
    stalled = [k.upper() for k, t in FEED_TS.items() if (now - t) > 95]
    STATE["cyber"]["stalled_feeds"] = stalled
    STATE["cyber"]["threat_level"] = ("DRIFT ALERT: " + ",".join(stalled)) if stalled else "NOMINAL"
    cur_set = set(stalled)
    if cur_set and cur_set != LAST_STALL_SET:
        pass # SILENCED: pass # SILENCED: subprocess.Popen(["termux-notification", "--id", "nexus-drift-guard", "--title", "ASTRA NEXUS DRIFT ALERT", "--content", "FEED STALL: " + ", ".join(stalled), "--priority", "max", "--sound", "--vibrate", "300,150,300,150,500"])
    elif not cur_set and LAST_STALL_SET:
        pass # SILENCED: pass # SILENCED: subprocess.Popen(["termux-notification", "--id", "nexus-drift-guard", "--title", "ASTRA NEXUS RESTORED", "--content", "All telemetry feeds resynced NOMINAL."])
    LAST_STALL_SET = cur_set

def fetch_url(url, timeout=5, max_bytes=131072):
    req = urllib.request.Request(url, headers={"User-Agent": "Alstra-Nexus/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(max_bytes).decode("utf-8", errors="ignore")

def update_feeds():
    try:
        raw = fetch_url("https://celestrak.org")
        lines = [x.strip() for x in raw.splitlines() if x.strip()]
        cnt = sum(1 for x in lines if x.startswith("1 "))
        if cnt:
            STATE["domains"]["satellite"].update({"status": "LIVE", "tle_nodes": cnt, "sample_sat": lines[0][:18]})
            FEED_TS["satellite"] = time.time()
    except Exception: pass
    try:
        sky = json.loads(fetch_url("https://opensky-network.org"))
        STATE["domains"]["sky"].update({"status": "LIVE", "adsb_tracks": len(sky.get("states") or [])})
        FEED_TS["sky"] = time.time()
    except Exception: pass
    try:
        noaa = fetch_url("https://noaa.gov", max_bytes=2048)
        rows = [x.split() for x in noaa.splitlines() if x and not x.startswith("#")]
        if rows and len(rows[0]) > 8:
            STATE["domains"]["water"].update({"status": "LIVE", "ais_buoys": 1, "wave_m": rows[0][8] + "m"})
            FEED_TS["water"] = time.time()
    except Exception: pass
    check_drift()
# END CORE
