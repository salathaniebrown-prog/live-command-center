import time, random

STATE = {
    "datacenter": "VIRTUAL-BYTES-HOME-DC // UNIFIED BUILDING-TO-HOME MESH",
    "vsan": {
        "nodes": 20,
        "online_nodes": 20,
        "cpu_capacity_ghz": 1000.0,
        "cpu_used_ghz": 642.5,
        "ram_total_tb": 10.24,
        "ram_used_tb": 6.84,
        "vsan_raw_tb": 960.0,
        "vsan_usable_tb": 640.0,
        "iops": 418500,
        "latency_ms": 0.42,
        "policy": "RAID-6 Erasure Coding (FTT=2)"
    },
    "edge_nodes": [
        {"id": "EDGE-GSO-01", "role": "SD-WAN / Inference", "cpu_ghz": 64.0, "temp_c": 41, "profile": "balanced", "status": "ONLINE"},
        {"id": "EDGE-GSO-02", "role": "Telemetry Collector", "cpu_ghz": 48.0, "temp_c": 38, "profile": "eco", "status": "ONLINE"},
        {"id": "EDGE-PTI-03", "role": "DWDM Optical Gateway", "cpu_ghz": 64.0, "temp_c": 43, "profile": "turbo", "status": "ONLINE"}
    ],
    "truenas_arrays": [
        {"pool": "TN-SCALE-NVME-01", "tier": "All-Flash NVMe", "raidz": "RAIDZ2", "total_tb": 240.0, "used_tb": 148.2, "dedup": "1.42x", "scrub": "HEALTHY"},
        {"pool": "TN-SCALE-HYBRID-02", "tier": "ZFS Bulk + L2ARC", "raidz": "RAIDZ3", "total_tb": 720.0, "used_tb": 412.6, "dedup": "1.18x", "scrub": "HEALTHY"}
    ],
    "cooling": {
        "aisle_containment": {
            "layout": "Alternating Hot/Cold Aisle Containment",
            "cold_supply_c": 18.4,
            "hot_exhaust_c": 33.8,
            "recirculation_leak_pct": 0.4,
            "sealed": True
        },
        "immersion_tanks": {
            "phase_mode": "two-phase",
            "fluid": "3M Novec / Fluorocarbon Dielectric",
            "submerged_boards": 16,
            "bath_temp_c": 49.2,
            "condenser_kw": 48.5,
            "fanless_pue": 1.028
        },
        "diy_switch_cooling": {
            "fans_mounted": 12,
            "spec": "140mm PWM Repurposed PC Fans (Zip-Tie Rack Mount)",
            "rail_voltage": "12.0V DC Adapter",
            "pwm_pct": 75,
            "rpm": 1350,
            "switch_temp_c": 31.2,
            "target": "Core 100GbE / Management Switches"
        }
    },
    "failover": {
        "enabled": True,
        "temp_threshold_c": 45.0,
        "pue_threshold": 1.050,
        "triggered": False,
        "last_reason": "NOMINAL"
    }
}

def get_thermal_finops_delta():
    c = STATE["cooling"]
    base_pue = 1.028 if c["immersion_tanks"]["phase_mode"] == "two-phase" else 1.044
    aisle_pen = 0.0 if c["aisle_containment"]["sealed"] else 0.022
    fan_pwm = c["diy_switch_cooling"]["pwm_pct"]
    fan_watts = round(12 * 3.6 * ((fan_pwm / 100.0) ** 2.2), 1)
    imm_watts = 420.0 if c["immersion_tanks"]["phase_mode"] == "two-phase" else 610.0
    cooling_watts = round(fan_watts + imm_watts + (0.0 if c["aisle_containment"]["sealed"] else 340.0), 1)
    effective_pue = round(base_pue + aisle_pen + (fan_pwm * 0.00008), 3)
    return {
        "effective_pue": effective_pue,
        "cooling_watts": cooling_watts,
        "fan_watts": fan_watts,
        "solar_offset_kw": round(16.24 - (cooling_watts / 1000.0), 2)
    }

def evaluate_thermal_failover():
    f = STATE["failover"]
    if not f["enabled"]:
        f["triggered"] = False
        f["last_reason"] = "AUTO-FAILOVER PAUSED"
        return
    tf = get_thermal_finops_delta()
    max_edge_temp = max(n["temp_c"] for n in STATE["edge_nodes"])
    switch_temp = STATE["cooling"]["diy_switch_cooling"]["switch_temp_c"]
    peak_temp = max(max_edge_temp, switch_temp)

    reasons = []
    if peak_temp >= f["temp_threshold_c"]:
        reasons.append(f"TEMP {peak_temp}C >= {f['temp_threshold_c']}C")
    if tf["effective_pue"] >= f["pue_threshold"]:
        reasons.append(f"PUE {tf['effective_pue']} >= {f['pue_threshold']}")

    if reasons:
        STATE["cooling"]["aisle_containment"]["sealed"] = True
        STATE["cooling"]["aisle_containment"]["recirculation_leak_pct"] = 0.4
        STATE["cooling"]["aisle_containment"]["cold_supply_c"] = 18.4
        STATE["cooling"]["immersion_tanks"]["phase_mode"] = "two-phase"
        STATE["cooling"]["immersion_tanks"]["bath_temp_c"] = 49.2
        STATE["cooling"]["immersion_tanks"]["fanless_pue"] = 1.028
        STATE["cooling"]["diy_switch_cooling"]["pwm_pct"] = 100
        STATE["cooling"]["diy_switch_cooling"]["rpm"] = 1800
        STATE["cooling"]["diy_switch_cooling"]["switch_temp_c"] = 28.0
        f["triggered"] = True
        f["last_reason"] = "FAILOVER ENGAGED (" + " & ".join(reasons) + ")"
    else:
        f["triggered"] = False
        f["last_reason"] = f"NOMINAL (Peak {peak_temp}C / PUE {tf['effective_pue']})"

def handle_vsan_rpc(method: str, params: dict):
    if method == "vsan.status":
        jitter = round(random.uniform(-3.5, 3.5), 1)
        used_ghz = round(min(980.0, max(120.0, STATE["vsan"]["cpu_used_ghz"] + jitter)), 1)
        STATE["vsan"]["cpu_used_ghz"] = used_ghz
        evaluate_thermal_failover()
        return {
            "ok": True,
            "ts": int(time.time()),
            "datacenter": STATE["datacenter"],
            "vsan": {**STATE["vsan"], "cpu_free_ghz": round(STATE["vsan"]["cpu_capacity_ghz"] - used_ghz, 1)},
            "edge_nodes": STATE["edge_nodes"],
            "truenas_arrays": STATE["truenas_arrays"],
            "cooling": STATE["cooling"],
            "finops_thermal": get_thermal_finops_delta(),
            "failover": STATE["failover"]
        }
    if method == "vsan.edge_config":
        node_id = params.get("node_id", "EDGE-GSO-01")
        profile = params.get("profile", "balanced")
        temp_map = {"eco": 36, "balanced": 41, "turbo": 47}
        for node in STATE["edge_nodes"]:
            if node["id"] == node_id:
                node["profile"] = profile
                node["temp_c"] = temp_map.get(profile, 41)
                evaluate_thermal_failover()
                return {"ok": True, "updated": node, "failover": STATE["failover"]}
        return {"ok": False, "error": f"Unknown edge node: {node_id}"}
    if method == "vsan.truenas_scrub":
        pool = params.get("pool", "TN-SCALE-NVME-01")
        for arr in STATE["truenas_arrays"]:
            if arr["pool"] == pool:
                arr["scrub"] = "SCRUB_VERIFIED"
                return {"ok": True, "array": arr}
        return {"ok": False, "error": f"Unknown TrueNAS pool: {pool}"}
    if method == "vsan.cooling_control":
        if "auto_failover" in params:
            STATE["failover"]["enabled"] = bool(params["auto_failover"])
        if "phase_mode" in params:
            pm = params["phase_mode"]
            STATE["cooling"]["immersion_tanks"]["phase_mode"] = pm
            STATE["cooling"]["immersion_tanks"]["bath_temp_c"] = 49.2 if pm == "two-phase" else 39.5
            STATE["cooling"]["immersion_tanks"]["fanless_pue"] = 1.028 if pm == "two-phase" else 1.044
        if "pwm_pct" in params:
            pwm = max(20, min(100, int(params["pwm_pct"])))
            STATE["cooling"]["diy_switch_cooling"]["pwm_pct"] = pwm
            STATE["cooling"]["diy_switch_cooling"]["rpm"] = int(pwm * 18)
            STATE["cooling"]["diy_switch_cooling"]["switch_temp_c"] = round(42.0 - (pwm * 0.14), 1)
        if "sealed" in params:
            sealed = bool(params["sealed"])
            STATE["cooling"]["aisle_containment"]["sealed"] = sealed
            STATE["cooling"]["aisle_containment"]["recirculation_leak_pct"] = 0.4 if sealed else 6.8
            STATE["cooling"]["aisle_containment"]["cold_supply_c"] = 18.4 if sealed else 22.9
        evaluate_thermal_failover()
        return {"ok": True, "cooling": STATE["cooling"], "finops_thermal": get_thermal_finops_delta(), "failover": STATE["failover"]}
    return None
