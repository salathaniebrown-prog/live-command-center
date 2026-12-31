import json, time
from vm_index import WRITE_Q

PEER_STATE = {
    "primary": "FACILITY-A (GREENSBORO-WEST)",
    "secondary": "DC-BETA (PIEDMONT-EAST)",
    "bridge": "3,000-STRAND DWDM // 3.2 Tb/s",
    "rtt_ms": 0.84,
    "mode": "ACTIVE_ACTIVE_SYNC",
    "replicated_pb": 18.4,
    "auto_mep_loop": True
}

def get_peering_and_mep():
    from vm_telemetry import read_hw
    from vm_twin_cx import TWIN_CX
    hw = read_hw()
    th = TWIN_CX["ai_thermal"]
    aisle_c = round(21.4 + (hw["temp_c"] - 30.0) * 0.35, 1)
    auto_triggered = False
    if PEER_STATE["auto_mep_loop"]:
        if aisle_c >= 24.5 or hw["temp_c"] >= 39.0:
            th["fan_pct"], th["ec_fan_rpm"], auto_triggered = 94, 3420, True
        else:
            th["fan_pct"] = max(62, min(88, int(55 + (aisle_c - 20.0) * 5)))
            th["ec_fan_rpm"] = int(3600 * (th["fan_pct"] / 100.0))
        th["predicted_peak_c"] = round(aisle_c + 11.5, 1)
    return {"ok": True, "peering": PEER_STATE, "mep_closed_loop": {"enabled": PEER_STATE["auto_mep_loop"], "iot_aisle_c": aisle_c, "ec_fan_pct": th["fan_pct"], "ec_fan_rpm": th["ec_fan_rpm"], "boost_active": auto_triggered}}

def toggle_peering_mode(mode="ACTIVE_ACTIVE_SYNC"):
    PEER_STATE["mode"] = mode
    PEER_STATE["rtt_ms"] = 0.84 if mode == "ACTIVE_ACTIVE_SYNC" else 0.91
    res = {"ok": True, "peering_mode": mode, "rtt_ms": PEER_STATE["rtt_ms"], "bridge": PEER_STATE["bridge"]}
    WRITE_Q.put((time.time(), 8355, "dcim.peering", json.dumps(res)[:256]))
    return res

def toggle_auto_mep(enabled=True):
    PEER_STATE["auto_mep_loop"] = bool(enabled)
    st = get_peering_and_mep()
    WRITE_Q.put((time.time(), 8355, "twin.auto_mep", json.dumps(st["mep_closed_loop"])[:256]))
    return st
