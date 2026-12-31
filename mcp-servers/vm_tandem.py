import json, time
from vm_index import WRITE_Q

TANDEM_STATE = {
    "account": "ASTRA-TANDEM-ENTERPRISE // GREENSBORO-HQ",
    "template": "ISO-19650_AI_HYPERSCALE_V4",
    "active_level": "ALL_LEVELS",
    "active_category": "ALL_MEP_STRUCT",
    "section_box": "FULL_ENVELOPE (100%)",
    "imports": [
        {"file": "FACILITY_A_STRUCT_ARCH.rvt", "format": "REVIT_2026", "elements": 48210, "status": "BOUND"},
        {"file": "MEP_CHW_480V_BUSWAY.ifc", "format": "IFC4_ADD2", "elements": 31940, "status": "BOUND"},
        {"file": "SUBSTATION_230KV_YARD.dwg", "format": "AUTOCAD_DWG", "elements": 12480, "status": "BOUND"}
    ],
    "facility_ops": {
        "energy_mwh_day": 412.8,
        "occupancy_pct": 94.2,
        "shift_lead": "ASTRA-NOC-ALPHA (24/7 ON-SITE)",
        "rest_streams": 18,
        "predictive_alerts": "0 CRITICAL / 1 ADVISORY (MHE FAN)"
    }
}

def get_tandem_status():
    return {"ok": True, "tandem": TANDEM_STATE}

def apply_tandem_filter(level=None, category=None, section_box=None):
    if level:
        TANDEM_STATE["active_level"] = level
    if category:
        TANDEM_STATE["active_category"] = category
    if section_box:
        TANDEM_STATE["section_box"] = section_box
    res = {"ok": True, "level": TANDEM_STATE["active_level"], "category": TANDEM_STATE["active_category"], "section_box": TANDEM_STATE["section_box"]}
    WRITE_Q.put((time.time(), 8355, "tandem.filter", json.dumps(res)[:256]))
    return res

def import_tandem_cad(filename="WHITE_SPACE_POD_B.ifc", fmt="IFC4_ADD2"):
    TANDEM_STATE["imports"].append({"file": filename, "format": fmt, "elements": 19850, "status": "BOUND"})
    res = {"ok": True, "imported": filename, "format": fmt, "total_models": len(TANDEM_STATE["imports"])}
    WRITE_Q.put((time.time(), 8355, "tandem.import", json.dumps(res)[:256]))
    return res
