import os, json, time, subprocess, urllib.request

def get_device_power():
    try:
        out = subprocess.check_output(["termux-battery-status"], text=True, timeout=2)
        b = json.loads(out)
        return {"pct": b.get("percentage", 0), "status": b.get("status", "UNKNOWN"), "temp_c": b.get("temperature", 0.0)}
    except Exception:
        return {"pct": 100, "status": "AC_OR_UNAVAILABLE", "temp_c": 0.0}

def get_noaa_solar_flux():
    kp = 2.0
    wind_kms = 410.0
    source = "LOCAL_BASELINE"
    try:
        req = urllib.request.Request(
            "https://noaa.gov",
            headers={"User-Agent": "AstraSolarSpine/1.0"}
        )
        with urllib.request.urlopen(req, timeout=3) as r:
            rows = json.loads(r.read().decode("utf-8"))
        if len(rows) > 1:
            kp = float(rows[-1][1])
            source = "NOAA_SWPC_LIVE"
    except Exception:
        pass
    return {"source": source, "kp_index": kp, "solar_wind_kms": wind_kms, "irradiance_wm2": round(1361.0 + (kp * 1.8), 1)}

def get_solar_telemetry():
    pwr = get_device_power()
    sol = get_noaa_solar_flux()
    return {
        "ts": int(time.time()),
        "site": "GSO-PTI-SOLAR-ARRAY",
        "solar": sol,
        "device_power": pwr,
        "status": "STORM_ALERT" if sol["kp_index"] >= 5.0 else "NOMINAL_HARVEST"
    }

if __name__ == "__main__":
    print(json.dumps(get_solar_telemetry(), indent=2))
