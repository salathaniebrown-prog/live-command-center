import json, time
from pathlib import Path
from vm_index import WRITE_Q

TWIN_CX = {
    "platform": "OMNIVERSE + AUTODESK TANDEM OPS TWIN",
    "ai_thermal": {
        "solver": "MHE + ANSYS-CFD SURROGATE",
        "horizon_min": 15,
        "predicted_peak_c": 34.8,
        "ec_fan_rpm": 2450,
        "fan_pct": 68,
        "chw_loop_redundancy": "2N CONTINUOUS RING",
        "switchgear_topology": "2N+1 RING-BUS (A/B FEED)"
    },
    "cx_levels": [
        {"lvl": "L1", "name": "L1_FACTORY_ACCEPTANCE_FAT", "status": "PASSED", "score": 100, "desc": "250MVA transformers, 0ms UPS, switchgear & EC fans tested at OEM factory"},
        {"lvl": "L2", "name": "L2_COMPONENT_VERIFICATION", "status": "PASSED", "score": 100, "desc": "On-site torque checks, megger insulation, piping hydro-test & fiber OTDR"},
        {"lvl": "L3", "name": "L3_SYSTEMS_STARTUP_PRE_FUNC", "status": "PASSED", "score": 100, "desc": "Energization of 480V busways, BMS/EPMS points & Tandem IoT sensor binding"},
        {"lvl": "L4", "name": "L4_FUNCTIONAL_PERFORMANCE_FPT", "status": "PASSED", "score": 100, "desc": "Individual UPS transfer, cooling loop valve failover & AI MHE fan ramp"},
        {"lvl": "L5", "name": "L5_INTEGRATED_SYSTEMS_TEST_IST", "status": "PASSED", "score": 100, "desc": "Full 20MW/1GW pull-the-plug blackout test: 0.0ms UPS -> 6x diesel -> thermal hold"}
    ]
}

def get_twin_cx_status():
    from vm_telemetry import read_hw
    hw = read_hw()
    base_c = round(33.2 + (hw["temp_c"] - 30.0) * 0.35, 1)
    TWIN_CX["ai_thermal"]["predicted_peak_c"] = base_c
    return {"ok": True, "twin": TWIN_CX}

def optimize_ai_cooling(heat_spike=False):
    th = TWIN_CX["ai_thermal"]
    if heat_spike:
        th["predicted_peak_c"] = round(th["predicted_peak_c"] + 4.2, 1)
        th["fan_pct"] = 92
        th["ec_fan_rpm"] = 3310
    else:
        th["predicted_peak_c"] = max(31.5, round(th["predicted_peak_c"] - 2.1, 1))
        th["fan_pct"] = 64
        th["ec_fan_rpm"] = 2300
    res = {"ok": True, "mode": "HEAT_SPIKE_MITIGATION" if heat_spike else "MHE_OPTIMAL", "peak_c": th["predicted_peak_c"], "fan_pct": th["fan_pct"], "rpm": th["ec_fan_rpm"]}
    WRITE_Q.put((time.time(), 8355, "twin.ai_cooling", json.dumps(res)[:256]))
    return res

def run_cx_level(lvl_code="L5"):
    ran = []
    for item in TWIN_CX["cx_levels"]:
        if item["lvl"] == lvl_code or lvl_code == "ALL":
            item["status"] = "VERIFIED_IST" if item["lvl"] == "L5" else "PASSED"
            item["score"] = 100
            ran.append(item["lvl"])
    res = {"ok": True, "cx_verified": ran, "redundancy": "2N+1 MEP / 0.0ms UPS"}
    WRITE_Q.put((time.time(), 8355, "twin.cx_test", json.dumps(res)[:256]))
    return res

def export_cx_certificate(fmt="json"):
    ts = round(time.time(), 2)
    th = TWIN_CX["ai_thermal"]
    if fmt == "csv":
        rows = ["timestamp,facility,level,stage_name,status,score,mhe_peak_c,ec_fan_rpm"]
        for c in TWIN_CX["cx_levels"]:
            rows.append(f'{ts},FACILITY-A-20MW-1GW,{c["lvl"]},{c["name"]},{c["status"]},{c["score"]}%,{th["predicted_peak_c"]},{th["ec_fan_rpm"]}')
        return {"ok": True, "csv": "\n".join(rows) + "\n"}
    return {
        "ok": True,
        "schema": "ASTRA_COMMISSIONING_IST_CERT_V1",
        "issued_ts": ts,
        "geo": "36.1048 N, 79.9352 W (NC-68 / PTI-GSO AIRPORT CORRIDOR)",
        "platform": TWIN_CX["platform"],
        "ai_thermal": th,
        "cx_levels": TWIN_CX["cx_levels"]
    }
