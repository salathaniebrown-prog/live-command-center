import os, json, time, subprocess, urllib.request

REMOTE_HOST = os.getenv("REMOTE_GPU_HOST", "127.0.0.1")

def get_remote_gpus():
    try:
        with urllib.request.urlopen(f"http://{REMOTE_HOST}:9400/gpu", timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"online": False, "host": REMOTE_HOST, "error": str(e), "gpus": []}

def get_celestrak_tle():
    sats = []
    try:
        req = urllib.request.Request("https://celestrak.org", headers={"User-Agent": "AstraOrbital/1.0"})
        with urllib.request.urlopen(req, timeout=3) as r:
            rows = json.loads(r.read().decode("utf-8"))
        for row in rows[:6]:
            sats.append({"name": row.get("OBJECT_NAME", "SAT"), "norad": row.get("NORAD_CAT_ID", 0), "inclination": float(row.get("INCLINATION", 51.6)), "mean_motion": float(row.get("MEAN_MOTION", 15.5))})
    except Exception:
        pass
    return {"source": "CELESTRAK_LIVE" if sats else "OFFLINE", "count": len(sats), "satellites": sats}

def apply_solar_load_balance():
    pct, status, temp_c = 100, "AC_POWER", 30.0
    try:
        b = json.loads(subprocess.check_output(["termux-battery-status"], text=True, timeout=2))
        pct, status, temp_c = b.get("percentage", 100), b.get("status", "UNKNOWN"), float(b.get("temperature", 30.0))
    except Exception:
        pass
    throttle = (pct < 35 and status == "DISCHARGING") or temp_c > 42.0
    if throttle:
        subprocess.run("renice +15 -p $(pgrep -f 'python3|llama-server') >/dev/null 2>&1 || true", shell=True)
    else:
        subprocess.run("renice 0 -p $(pgrep -f 'python3|llama-server') >/dev/null 2>&1 || true", shell=True)
    return {"battery_pct": pct, "power_state": status, "temp_c": temp_c, "mode": "THROTTLED_ECO" if throttle else "FULL_PERFORMANCE"}

def get_unified_space_gpu():
    return {"ts": int(time.time()), "power_governor": apply_solar_load_balance(), "remote_gpu": get_remote_gpus(), "orbital_tle": get_celestrak_tle()}

if __name__ == "__main__":
    print(json.dumps(get_unified_space_gpu(), indent=2))
