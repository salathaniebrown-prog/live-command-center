import time

PIVOT_STATE = {
    "title": "THE GREAT PIVOT // CRYPTO MINING SITES -> ENTERPRISE AI DATA CENTERS",
    "operator": "Salathaniel S A Brown Sr",
    "power_and_breakers": {
        "continuous_load_mw": 240.0,
        "breaker_topology": "4000A High-Density Air Circuit Breakers + Dual-Bus STS PDUs",
        "thermal_density_kw_rack": 85.0,
        "duty_cycle": "24/7 Continuous Industrial Load"
    },
    "airflow_and_fleet": {
        "pressure_mode": "NEGATIVE_AIR_PRESSURE",
        "evacuation_fans": "48x High-Static-Pressure Exhaust Evacuation Fans (100% Active)",
        "asic_operating_temp_c": 42.5,
        "fleet_monitor": "Linux ASIC Fleet + Automated Stratum V2 Pool Sync + SNMP PDU Telemetry",
        "hashrate_ehs": 6.4
    },
    "grid_interconnection_pivot": {
        "permitted_capacity_mw": 300.0,
        "repurposed_ai_mw": 180.0,
        "legacy_mining_mw": 120.0,
        "queue_bottleneck_saved_months": 42,
        "substation_status": "PRE-EXISTING 230kV INTERCONNECT BYPASSES 4-YEAR QUEUE"
    },
    "structural_and_fiber": {
        "envelope_upgrade": "Industrial Mining Shed -> Sealed Hot/Cold Containment AI Data Hall",
        "fiber_routes": "Dual-Path Diverse 3,000-Strand DWDM 3.2 Tb/s Dark Fiber Rings",
        "transformer_overhaul": "Phase 2/3 Liquid-Filled 34.5kV->480V Step-Down Overhaul (78% Complete)"
    },
    "treasury_and_hyperscalers": {
        "btc_reserve_held": 1850.0,
        "btc_liquidated_for_capex": 650.0,
        "capex_funded_usd_m": 62.4,
        "hyperscaler_leases": [
            {"tenant": "CoreWeave AI Compute Cluster", "capacity_mw": 100.0, "term_yr": 10, "arr_usd_m": 145.0, "status": "SIGNED_ACTIVE"},
            {"tenant": "Microsoft Azure AI Infrastructure", "capacity_mw": 80.0, "term_yr": 12, "arr_usd_m": 128.0, "status": "SIGNED_ACTIVE"}
        ]
    }
}

def handle_pivot_rpc(method: str, params: dict):
    if method == "pivot.status":
        g = PIVOT_STATE["grid_interconnection_pivot"]
        pct = round((g["repurposed_ai_mw"] / g["permitted_capacity_mw"]) * 100.0, 1)
        return {"ok": True, "ts": int(time.time()), "ai_conversion_pct": pct, **PIVOT_STATE}

    if method == "pivot.convert_mw":
        step = float(params.get("mw", 20.0))
        g = PIVOT_STATE["grid_interconnection_pivot"]
        move = min(step, g["legacy_mining_mw"])
        g["legacy_mining_mw"] = round(g["legacy_mining_mw"] - move, 1)
        g["repurposed_ai_mw"] = round(g["repurposed_ai_mw"] + move, 1)
        PIVOT_STATE["airflow_and_fleet"]["hashrate_ehs"] = round(max(0.0, PIVOT_STATE["airflow_and_fleet"]["hashrate_ehs"] - (move * 0.04)), 2)
        return {"ok": True, "grid_interconnection_pivot": g}

    if method == "pivot.liquidate_btc":
        btc_amt = float(params.get("btc", 50.0))
        t = PIVOT_STATE["treasury_and_hyperscalers"]
        sold = min(btc_amt, t["btc_reserve_held"])
        t["btc_reserve_held"] = round(t["btc_reserve_held"] - sold, 2)
        t["btc_liquidated_for_capex"] = round(t["btc_liquidated_for_capex"] + sold, 2)
        t["capex_funded_usd_m"] = round(t["capex_funded_usd_m"] + (sold * 0.096), 2)
        return {"ok": True, "treasury_and_hyperscalers": t}

    if method == "pivot.toggle_airflow":
        af = PIVOT_STATE["airflow_and_fleet"]
        af["pressure_mode"] = "HYBRID_LIQUID_NEGATIVE_PRESSURE" if af["pressure_mode"] == "NEGATIVE_AIR_PRESSURE" else "NEGATIVE_AIR_PRESSURE"
        return {"ok": True, "airflow_and_fleet": af}

    return None
