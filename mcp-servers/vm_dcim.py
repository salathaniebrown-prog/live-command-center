import json, os, time
from pathlib import Path
from vm_index import DB_PATH, WRITE_Q

BMC_STATE = {
    "PROX-A01-H100": {"power": "On", "rack": "R01-U04", "kw": 42.5, "gpu": "16x H100", "temp_c": 34.2, "lat_ms": 0.41},
    "PROX-A02-H100": {"power": "On", "rack": "R01-U12", "kw": 44.1, "gpu": "16x H100", "temp_c": 35.8, "lat_ms": 0.48},
    "PROX-B01-5060": {"power": "On", "rack": "R02-U08", "kw": 18.4, "gpu": "10x RTX5060Ti", "temp_c": 32.1, "lat_ms": 0.36},
    "STOR-A03-NVME": {"power": "On", "rack": "R02-U24", "kw": 9.2, "gpu": "48PB NVMe-oF", "temp_c": 29.5, "lat_ms": 0.19},
    "DWDM-A04-CORE": {"power": "On", "rack": "R03-U40", "kw": 6.8, "gpu": "3.2Tb/s Optical", "temp_c": 31.0, "lat_ms": 0.12},
}

def measure_disk_latency():
    t0 = time.perf_counter()
    try:
        if DB_PATH.exists():
            with open(DB_PATH, "rb") as f:
                f.read(4096)
    except Exception:
        pass
    return round((time.perf_counter() - t0) * 1000.0, 3)

def get_dcim_state():
    disk_ms = measure_disk_latency()
    total_kw = round(sum(n["kw"] for n in BMC_STATE.values() if n["power"] == "On"), 1)
    nodes = []
    for nid, info in BMC_STATE.items():
        nodes.append({
            "id": nid,
            "power": info["power"],
            "rack": info["rack"],
            "kw": info["kw"],
            "spec": info["gpu"],
            "temp_c": info["temp_c"],
            "disk_lat_ms": round(info["lat_ms"] + disk_ms, 2)
        })
    return {
        "ok": True,
        "facility": {
            "name": "FACILITY-A // 1 GW AI DATACENTER",
            "geo": "36.1048 N, 79.9352 W (NC-68 / PTI-GSO AIRPORT CORRIDOR)",
            "capacity_mw": 1000,
            "active_it_kw": total_kw,
            "pue": 1.08,
            "disk_io_ms": disk_ms
        },
                "cooling": {
            "system": "HONEYCOMB_EVAPORATIVE_AIR_LOOP",
            "intake_ambient_c": 18.4,
            "cold_aisle_supply_c": 13.8,
            "hot_aisle_exhaust_c": 34.6,
            "delta_t_c": 20.8,
            "water_flow_lpm": 4820,
            "wue_l_kwh": 0.14
        },
                "optical_mpoe": {
            "trunk": "MPOE-01..04 // 3,000-STRAND DWDM",
            "bandwidth_tbps": 3.2,
            "optical_loss_db": 1.18,
            "span": "GREENSBORO-WEST <-> PIEDMONT-EAST"
        },
        "ae_storage": {
            "raw_capacity_pb": 24.0,
            "usable_pb": 21.6,
            "codec": "DUAL-NET-AUTOENCODER-Z16",
            "compression_ratio": "4.8:1",
            "active_datasets_pb": 18.4
        },
        "nodes": nodes,
        "topology": [
            "PROX-A01-H100 -> STOR-A03-NVME (400GbE RoCEv2)",
            "PROX-A02-H100 -> STOR-A03-NVME (400GbE RoCEv2)",
            "PROX-B01-5060 -> DWDM-A04-CORE (1.6Tb/s Spine)",
            "STOR-A03-NVME -> DWDM-A04-CORE (3.2Tb/s Bridge)"
        ]
    }

def bmc_power_action(node_id, action):
    if node_id not in BMC_STATE:
        return {"ok": False, "error": f"Unknown Redfish node: {node_id}"}
    if action in ("On", "GracefulRestart", "PowerCycle"):
        BMC_STATE[node_id]["power"] = "On"
    elif action == "ForceOff":
        BMC_STATE[node_id]["power"] = "Off"
    res = {"ok": True, "redfish_target": node_id, "reset_type": action, "power_state": BMC_STATE[node_id]["power"]}
    WRITE_Q.put((time.time(), 8355, "redfish.bmc", json.dumps(res)[:256]))
    return res

OPT_AE_SIM = {"loss_db": 1.18, "ratio": 4.8, "raw_pb": 24.0}

def simulate_optical_ae(loss_delta=0.0, ratio=None):
    if loss_delta == "reset":
        OPT_AE_SIM["loss_db"] = 1.18
    else:
        OPT_AE_SIM["loss_db"] = round(max(0.45, min(6.50, OPT_AE_SIM["loss_db"] + float(loss_delta))), 2)
    if ratio is not None:
        OPT_AE_SIM["ratio"] = round(float(ratio), 1)
    usable = round(min(OPT_AE_SIM["raw_pb"], 4.5 * OPT_AE_SIM["ratio"]), 2)
    res = {
        "ok": True,
        "optical_loss_db": OPT_AE_SIM["loss_db"],
        "link_health": "NOMINAL" if OPT_AE_SIM["loss_db"] < 2.5 else "HIGH_ATTENUATION",
        "ae_ratio": f"{OPT_AE_SIM['ratio']}:1",
        "usable_pb": usable
    }
    WRITE_Q.put((time.time(), 8355, "dcim.opt_ae", json.dumps(res)[:256]))
    return res

def generate_ue5_usda():
    from vm_substation import get_substation_status
    dc = get_dcim_state()
    sub = get_substation_status().get("substation", {})
    rep_dir = Path.home() / "projects/GIT-BASH/reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    out_file = rep_dir / "facility_a_1gw_twin.usda"

    rack_prims = []
    for idx, n in enumerate(dc.get("nodes", [])):
        rack_prims.append(
            f'        def Xform "{n["id"].replace("-", "_")}" (\n'
            f'            customData = {{ string rack = "{n["rack"]}"; string power = "{n["power"]}"; double kw = {n["kw"]}; double lat_ms = {n["disk_lat_ms"]}; }}\n'
            f'        ) {{ double3 xformOp:translate = ({idx * 4.5}, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }}'
        )

    usda = (
        '#usda 1.0\n(\n    defaultPrim = "FacilityA_1GW_Twin"\n    metersPerUnit = 1.0\n    upAxis = "Z"\n)\n\n'
        'def Xform "FacilityA_1GW_Twin" (\n'
        f'    customData = {{ string geo = "36.0726N_79.7920W_Greensboro"; double capacity_mw = 1000.0; string grid_feed = "{sub.get("grid_feed", "LOCKED")}"; double optical_loss_db = {OPT_AE_SIM["loss_db"]}; string ae_ratio = "{OPT_AE_SIM["ratio"]}:1"; }}\n'
        ')\n{\n'
        '    def Xform "Substation_230kV_Yard" { double3 xformOp:translate = (-45.0, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "UPS_ZeroDrop_Bank_120MWh" { double3 xformOp:translate = (-20.0, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "Diesel_Standby_6x_24MW" { double3 xformOp:translate = (-20.0, 25.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "MPOE_3000_Strand_DWDM" { double3 xformOp:translate = (0.0, -18.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "Compute_Hall_Alpha"\n    {\n' + "\n".join(rack_prims) + '\n    }\n}\n'
    )
    out_file.write_text(usda)
    WRITE_Q.put((time.time(), 8355, "dcim.export_usda", str(out_file)))
    return {"ok": True, "path": str(out_file), "usda": usda}

OPT_AE_SIM = {"loss_db": 1.18, "ratio": 4.8, "raw_pb": 24.0}

def simulate_optical_ae(loss_delta=0.0, ratio=None):
    if loss_delta == "reset":
        OPT_AE_SIM["loss_db"] = 1.18
    else:
        OPT_AE_SIM["loss_db"] = round(max(0.45, min(6.50, OPT_AE_SIM["loss_db"] + float(loss_delta))), 2)
    if ratio is not None:
        OPT_AE_SIM["ratio"] = round(float(ratio), 1)
    usable = round(min(OPT_AE_SIM["raw_pb"], 4.5 * OPT_AE_SIM["ratio"]), 2)
    res = {
        "ok": True,
        "optical_loss_db": OPT_AE_SIM["loss_db"],
        "link_health": "NOMINAL" if OPT_AE_SIM["loss_db"] < 2.5 else "HIGH_ATTENUATION",
        "ae_ratio": f"{OPT_AE_SIM['ratio']}:1",
        "usable_pb": usable
    }
    WRITE_Q.put((time.time(), 8355, "dcim.opt_ae", json.dumps(res)[:256]))
    return res

def generate_ue5_usda():
    from vm_substation import get_substation_status
    dc = get_dcim_state()
    sub = get_substation_status().get("substation", {})
    rep_dir = Path.home() / "projects/GIT-BASH/reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    out_file = rep_dir / "facility_a_1gw_twin.usda"

    rack_prims = []
    for idx, n in enumerate(dc.get("nodes", [])):
        rack_prims.append(
            f'        def Xform "{n["id"].replace("-", "_")}" (\n'
            f'            customData = {{ string rack = "{n["rack"]}"; string power = "{n["power"]}"; double kw = {n["kw"]}; double lat_ms = {n["disk_lat_ms"]}; }}\n'
            f'        ) {{ double3 xformOp:translate = ({idx * 4.5}, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }}'
        )

    usda = (
        '#usda 1.0\n(\n    defaultPrim = "FacilityA_1GW_Twin"\n    metersPerUnit = 1.0\n    upAxis = "Z"\n)\n\n'
        'def Xform "FacilityA_1GW_Twin" (\n'
        f'    customData = {{ string geo = "36.0726N_79.7920W_Greensboro"; double capacity_mw = 1000.0; string grid_feed = "{sub.get("grid_feed", "LOCKED")}"; double optical_loss_db = {OPT_AE_SIM["loss_db"]}; string ae_ratio = "{OPT_AE_SIM["ratio"]}:1"; }}\n'
        ')\n{\n'
        '    def Xform "Substation_230kV_Yard" { double3 xformOp:translate = (-45.0, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "UPS_ZeroDrop_Bank_120MWh" { double3 xformOp:translate = (-20.0, 0.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "Diesel_Standby_6x_24MW" { double3 xformOp:translate = (-20.0, 25.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "MPOE_3000_Strand_DWDM" { double3 xformOp:translate = (0.0, -18.0, 0.0); uniform token[] xformOpOrder = ["xformOp:translate"]; }\n'
        '    def Xform "Compute_Hall_Alpha"\n    {\n' + "\n".join(rack_prims) + '\n    }\n}\n'
    )
    out_file.write_text(usda)
    WRITE_Q.put((time.time(), 8355, "dcim.export_usda", str(out_file)))
    return {"ok": True, "path": str(out_file), "usda": usda}
