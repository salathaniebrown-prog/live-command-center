import time, random

SUB_FEEDS = {
    "substation": "230kV / 34.5kV / 480V TRI-FEED SUBSTATION [GREENSBORO-HQ <-> PIEDMONT-EAST]",
    "total_output_mw": 1042.8,
    "grid_frequency_hz": 60.00,
    "sources": [
        {"id": "SRC-SOLAR", "name": "Rooftop & Orbital Solar Matrix", "mw": 318.4, "telemetry": "99.4% Inverter Eff | 16.2 kW Local + 318 MW Array", "status": "LOCKED_ACTIVE"},
        {"id": "SRC-SAT", "name": "LEO / GEO Satellite Beamed Power & Ephemeris", "mw": 142.0, "telemetry": "6 LEO Locks | Rectenna Microwave Harvest + Ka-Band Sync", "status": "LOCKED_ACTIVE"},
        {"id": "SRC-RADAR-DOP", "name": "Phased-Array Radar & Doppler Weather Wind/RF Grid", "mw": 68.5, "telemetry": "AESA + NEXRAD Doppler Wind-Shear Predictive Load Balance", "status": "LOCKED_ACTIVE"},
        {"id": "SRC-SUBMARINE", "name": "Subsea Hydro-Thermal & HVDC Ocean Loop Cable", "mw": 214.0, "telemetry": "Submarine HVDC Trunk + Deep-Ocean Thermal Gradient", "status": "LOCKED_ACTIVE"},
        {"id": "SRC-GAS-OIL", "name": "Combined-Cycle Natural Gas & Dual-Fuel Oil Peakers", "mw": 299.9, "telemetry": "6x Diesel/Oil Failover + H2-Blend Gas Turbines (Hot Standby)", "status": "DISPATCH_READY"}
    ]
}

def handle_sub_multisource_rpc(method: str, params: dict):
    if method == "substation.multisource":
        total = 0.0
        for s in SUB_FEEDS["sources"]:
            s["mw"] = round(max(10.0, s["mw"] + random.uniform(-1.4, 1.4)), 1)
            total += s["mw"]
        SUB_FEEDS["total_output_mw"] = round(total, 1)
        return {"ok": True, "ts": int(time.time()), **SUB_FEEDS}
    if method == "substation.boost_feed":
        sid = params.get("id", "SRC-SOLAR")
        delta = float(params.get("delta_mw", 25.0))
        for s in SUB_FEEDS["sources"]:
            if s["id"] == sid:
                s["mw"] = round(max(0.0, s["mw"] + delta), 1)
                SUB_FEEDS["total_output_mw"] = round(sum(x["mw"] for x in SUB_FEEDS["sources"]), 1)
                return {"ok": True, "updated": s, "total_output_mw": SUB_FEEDS["total_output_mw"]}
        return {"ok": False, "error": f"Unknown source {sid}"}
    return None
