import json, subprocess, threading, time, urllib.request

ENV_AI_STATE = {
    "sector": "GREENSBORO-NC",
    "temp_f": None,
    "wind_mph": None,
    "battery_pct": None,
    "thermal_c": None,
    "ai_readiness_score": 100
}

def _poll_local_env():
    while True:
        try:
            u = "https://open-meteo.com"
            data = json.loads(urllib.request.urlopen(u, timeout=5).read().decode())
            cur = data.get("current", {})
            ENV_AI_STATE["temp_f"] = cur.get("temperature_2m")
            ENV_AI_STATE["wind_mph"] = cur.get("wind_speed_10m")
        except Exception:
            pass
        try:
            bat = json.loads(subprocess.check_output(["termux-battery-status"], timeout=2).decode())
            ENV_AI_STATE["battery_pct"] = bat.get("percentage")
            ENV_AI_STATE["thermal_c"] = bat.get("temperature")
        except Exception:
            pass
        t_c = ENV_AI_STATE["thermal_c"] or 32.0
        b_p = ENV_AI_STATE["battery_pct"] or 80
        ENV_AI_STATE["ai_readiness_score"] = max(0, min(100, int(b_p - max(0, (t_c - 38.0) * 4))))
        time.sleep(20)

threading.Thread(target=_poll_local_env, daemon=True).start()
