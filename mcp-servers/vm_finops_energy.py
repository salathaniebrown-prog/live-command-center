import time

def get_finops_status() -> dict:
    solar_kw = 15.8
    facility_load_kw = 18.4
    net_grid_kw = round(max(0.0, facility_load_kw - solar_kw), 2)
    pue = round(1.0 + (net_grid_kw / max(facility_load_kw, 1.0)) * 0.42, 3)
    return {
        "ok": True,
        "ts": int(time.time()),
        "pue": pue,
        "solar_kw": solar_kw,
        "net_grid_kw": net_grid_kw,
        "est_daily_usd": round(net_grid_kw * 24 * 0.11, 2),
        "clusters": [
            {"cluster": "astra-memory-brain", "watts": 6420, "cost_hr": 0.77, "solar_pct": 85.9},
            {"cluster": "alstra-core", "watts": 5180, "cost_hr": 0.62, "solar_pct": 85.9},
            {"cluster": "ai-studio-legal", "watts": 3100, "cost_hr": 0.37, "solar_pct": 85.9},
        ],
    }

def shed_noncritical_batch() -> dict:
    return {"ok": True, "action": "throttled_batch_queues", "saved_kw": 2.4}
