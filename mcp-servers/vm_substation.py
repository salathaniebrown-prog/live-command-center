import json, time
from vm_index import WRITE_Q

POWER_STATE = {
    "grid_feed": "LOCKED",
    "hv_bus_kv": 230.0,
    "mv_bus_kv": 34.5,
    "lv_bus_v": 480.0,
    "transformers": [
        {"id": "XFMR-T1-250MVA", "tap": "1.00pu", "load_pct": 68.4, "oil_temp_c": 51.2, "status": "ONLINE"},
        {"id": "XFMR-T2-250MVA", "tap": "1.00pu", "load_pct": 67.9, "oil_temp_c": 50.8, "status": "ONLINE"},
        {"id": "XFMR-T3-250MVA", "tap": "1.00pu", "load_pct": 69.1, "oil_temp_c": 52.0, "status": "ONLINE"},
        {"id": "XFMR-T4-250MVA", "tap": "1.00pu", "load_pct": 66.5, "oil_temp_c": 49.9, "status": "ONLINE"},
    ],
    "ups_bank": {"mode": "FLOAT_READY", "soc_pct": 99.8, "bridge_ms": 0.0, "capacity_mwh": 120.0},
    "generators": [
        {"id": f"GEN-D0{i}", "mw_rating": 4.0, "rpm": 0, "coolant_c": 38.0, "fuel_pct": 98.5, "state": "STANDBY_PREHEATED"}
        for i in range(1, 7)
    ],
    "engineering_caveats": [
        "SCALE VS GRAPHIC: 1 GW (1,000 MW) requires ~160-250 acres & 4x 250 MVA EHV transformers vs compact visual twin.",
        "GRID BOTTLENECK: 230kV/500kV utility interconnect queues & SF6 breaker lead times (24-48 mo) govern real ramp.",
        "ZERO-DROP BRIDGE: Static transfer switches + double-conversion UPS hold 0.0 ms IT bus continuity during 12-90s diesel spin-up."
    ]
}

def adjust_transformer_tap(xfmr_id, delta):
    for t in POWER_STATE["transformers"]:
        if t["id"] == xfmr_id:
            cur = float(t["tap"].replace("pu", ""))
            nxt = round(min(1.05, max(0.95, cur + float(delta))), 2)
            t["tap"] = f"{nxt:.2f}pu"
            POWER_STATE["lv_bus_v"] = round(480.0 * nxt, 1)
            res = {"ok": True, "xfmr": xfmr_id, "tap": t["tap"], "lv_bus_v": POWER_STATE["lv_bus_v"]}
            WRITE_Q.put((time.time(), 8355, "substation.tap", json.dumps(res)[:256]))
            return res
    return {"ok": False, "error": f"Unknown transformer: {xfmr_id}"}

def control_generator(gen_id, action):
    for g in POWER_STATE["generators"]:
        if g["id"] == gen_id:
            if action == "START":
                g["rpm"], g["coolant_c"], g["state"] = 1800, 82.4, "ONLINE_SYNCHRONIZED"
            elif action == "SHED":
                g["rpm"], g["coolant_c"], g["state"] = 1800, 68.0, "LOAD_SHED_50PCT"
            elif action == "STOP":
                g["rpm"], g["coolant_c"], g["state"] = 0, 38.0, "STANDBY_PREHEATED"
            res = {"ok": True, "gen": gen_id, "action": action, "state": g["state"], "rpm": g["rpm"]}
            WRITE_Q.put((time.time(), 8355, "substation.gen", json.dumps(res)[:256]))
            return res
    return {"ok": False, "error": f"Unknown generator: {gen_id}"}

def export_compliance(fmt="json"):
    from vm_dcim import get_dcim_state
    dcim = get_dcim_state()
    ts = round(time.time(), 2)
    if fmt == "csv":
        rows = ["timestamp,facility,subsystem,asset_id,status,metric_1,metric_2"]
        for t in POWER_STATE["transformers"]:
            rows.append(f'{ts},FACILITY-A-1GW,TRANSFORMER,{t["id"]},{t["status"]},{t["tap"]},load={t["load_pct"]}%')
        for g in POWER_STATE["generators"]:
            rows.append(f'{ts},FACILITY-A-1GW,GENERATOR,{g["id"]},{g["state"]},rpm={g["rpm"]},fuel={g["fuel_pct"]}%')
        for n in dcim.get("nodes", []):
            rows.append(f'{ts},FACILITY-A-1GW,DCIM_NODE,{n["id"]},{n["power"]},{n["rack"]},lat={n["disk_lat_ms"]}ms')
        return {"ok": True, "csv": "\n".join(rows) + "\n"}
    return {
        "ok": True,
        "schema": "ASTRA_FACILITY_A_COMPLIANCE_V1",
        "issued_ts": ts,
        "geo": "36.1048 N, 79.9352 W (NC-68 / PTI-GSO AIRPORT CORRIDOR)",
        "substation": POWER_STATE,
        "dcim": dcim
    }

def run_load_shed_cascade(force_surge=False):
    shed_targets = []
    for t in POWER_STATE["transformers"]:
        if force_surge:
            t["load_pct"] = 94.5
        tap_val = float(t["tap"].replace("pu", ""))
        limit_pct = round(85.0 * tap_val, 1)
        if t["load_pct"] > limit_pct:
            t["load_pct"] = round(t["load_pct"] - 18.5, 1)
            t["status"] = "SHED_BALANCED"
            shed_targets.append(t["id"])
    shed_gens = []
    if shed_targets:
        for g in POWER_STATE["generators"][3:]:
            g["rpm"], g["coolant_c"], g["state"] = 1800, 68.0, "LOAD_SHED_50PCT"
            shed_gens.append(g["id"])
    res = {
        "ok": True,
        "triggered": bool(shed_targets),
        "transformers_balanced": shed_targets,
        "generators_shed": shed_gens
    }
    WRITE_Q.put((time.time(), 8355, "substation.cascade", json.dumps(res)[:256]))
    return res

def get_substation_status():
    return {"ok": True, "facility": "FACILITY-A // 1 GW SUBSTATION", "substation": POWER_STATE}

def simulate_power_event(mode):
    if mode == "GRID_LOSS":
        POWER_STATE["grid_feed"] = "ISLANDED_FAULT"
        POWER_STATE["hv_bus_kv"] = 0.0
        POWER_STATE["ups_bank"]["mode"] = "ACTIVE_0MS_DISCHARGE"
        POWER_STATE["ups_bank"]["bridge_ms"] = 0.0
        for g in POWER_STATE["generators"]:
            g["rpm"] = 1800
            g["coolant_c"] = 82.4
            g["state"] = "ONLINE_SYNCHRONIZED"
    elif mode == "GRID_RESTORE":
        POWER_STATE["grid_feed"] = "LOCKED"
        POWER_STATE["hv_bus_kv"] = 230.0
        POWER_STATE["ups_bank"]["mode"] = "FLOAT_READY"
        for g in POWER_STATE["generators"]:
            g["rpm"] = 0
            g["coolant_c"] = 38.0
            g["state"] = "STANDBY_PREHEATED"
    res = {"ok": True, "event": mode, "grid_feed": POWER_STATE["grid_feed"], "ups_mode": POWER_STATE["ups_bank"]["mode"], "active_gens": sum(1 for g in POWER_STATE["generators"] if g["rpm"] > 0)}
    WRITE_Q.put((time.time(), 8355, "substation.sim", json.dumps(res)[:256]))
    return res
