import hashlib, json, re, time, urllib.request

_SEEN_HASHES = set()
_LAST_VIS_PUSH = 0.0

def push_vision_frame(fps, latency_ms, detections):
    global _LAST_VIS_PUSH
    now = time.time()
    if now - _LAST_VIS_PUSH < 0.25:
        return
    _LAST_VIS_PUSH = now
    payload = json.dumps({
        "active": True,
        "fps": round(float(fps), 1),
        "latency_ms": int(latency_ms),
        "detections": detections or []
    }).encode()
    for pt in (8160, 8152):
        url = "http://" + "127.0.0.1" + ":" + str(pt) + "/api/vision"
        try:
            urllib.request.urlopen(urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}), timeout=0.2)
        except Exception:
            pass

def vision_auto_upgrade(ocr_text, target="", mode="merge"):
    code = (ocr_text or "").strip()
    if len(code) < 12 or not re.search(r"\b(def |class |import |async def |function |const |echo |curl |for |while |if )\b", code):
        return None
    digest = hashlib.sha256(code.encode()).hexdigest()[:16]
    if digest in _SEEN_HASHES:
        return {"ok": True, "dedup": True, "sha256": digest}
    _SEEN_HASHES.add(digest)
    url = "http://" + "127.0.0.1" + ":" + str(8160) + "/api/vision-upgrade"
    try:
        req = urllib.request.Request(url, data=json.dumps({"code": code, "target": target, "mode": mode}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=4) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        return {"ok": False, "error": str(e)}
# END VISION BRIDGE
