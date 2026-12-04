import collections, hashlib, json, os, threading, time

ROOT = os.path.expanduser("~/live-command-center")
LOG_PATH = os.path.join(ROOT, "blackbox_ring.jsonl")
_RING = collections.deque(maxlen=300)
_LOCK = threading.Lock()
_PREV_HASH = "GENESIS00000"

_LAST_MERGED = "Ready"
def record_frame(domains, cyber, vision, twin, mirror, last_merge="Ready"):
    global _PREV_HASH, _LAST_MERGED
    stalls = cyber.get("stalled_feeds", [])
    ev = ""
    if stalls:
        ev = "STALL:" + ",".join(stalls)
    elif last_merge != _LAST_MERGED and last_merge != "Ready":
        ev = "MERGE:" + last_merge.split()[0]
    _LAST_MERGED = last_merge
    frame = {
        "ts": round(time.time(), 2),
        "utc": time.strftime("%H:%M:%S"),
        "sat": domains.get("satellite", {}).get("tle_nodes", 0),
        "sky": domains.get("sky", {}).get("adsb_tracks", 0),
        "gnd": domains.get("ground", {}).get("cpu_load", 0),
        "h2o": domains.get("water", {}).get("wave_m", "--"),
        "vis_fps": vision.get("fps", 0),
        "vis_obj": len(vision.get("detections") or []),
        "bus_v": (twin.get("solar_hybrid_bus") or {}).get("bus_v", 0),
        "mirror": mirror.get("mirror_hash", "--"),
        "stalls": stalls,
        "event": ev
    }
    raw = (_PREV_HASH + json.dumps(frame, sort_keys=True)).encode()
    chain_hash = hashlib.blake2b(raw, digest_size=6).hexdigest().upper()
    frame["prev"] = _PREV_HASH
    frame["hash"] = chain_hash
    _PREV_HASH = chain_hash
    with _LOCK:
        _RING.append(frame)
        if len(_RING) % 5 == 0:
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                for item in _RING:
                    f.write(json.dumps(item) + "\n")
    return frame

def get_timeline(limit=60):
    with _LOCK:
        items = list(_RING)[-limit:]
    return {"ok": True, "count": len(_RING), "head_hash": _PREV_HASH, "frames": items}
# END BLACKBOX
