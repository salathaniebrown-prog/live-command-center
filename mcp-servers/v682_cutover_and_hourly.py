import json, os, threading, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
HOURLY_DIR = os.path.join(BASE_DIR, "reports", "hourly")
CUTOVER = {"active": False, "started_at": 0.0, "duration_sec": 90, "gens_online": 0, "grid_mode": "UTILITY_PRIMARY"}

def trigger_cutover():
    CUTOVER["active"] = True
    CUTOVER["started_at"] = time.time()
    CUTOVER["gens_online"] = 20
    CUTOVER["grid_mode"] = "DIESEL_GEN_20X_CUTOVER"
    return get_cutover_state()

def get_cutover_state():
    if CUTOVER["active"]:
        elapsed = time.time() - CUTOVER["started_at"]
        rem = max(0, round(CUTOVER["duration_sec"] - elapsed, 1))
        if rem == 0:
            CUTOVER["active"] = False
            CUTOVER["gens_online"] = 0
            CUTOVER["grid_mode"] = "UTILITY_PRIMARY"
        return {"active": CUTOVER["active"], "remaining_sec": rem, "gens_online": CUTOVER["gens_online"], "grid_mode": CUTOVER["grid_mode"]}
    return {"active": False, "remaining_sec": 0, "gens_online": 0, "grid_mode": "UTILITY_PRIMARY"}

def start_hourly_archiver(report_fn):
    def _loop():
        while True:
            try:
                os.makedirs(HOURLY_DIR, exist_ok=True)
                ts = time.strftime("%Y%m%d_%H%M%S")
                data = report_fn()
                with open(os.path.join(HOURLY_DIR, f"twin_health_{ts}.json"), "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except Exception:
                pass
            time.sleep(3600)
    threading.Thread(target=_loop, daemon=True).start()
