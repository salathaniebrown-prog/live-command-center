import json, random, time
from vm_index import WRITE_Q

IOT_WSN = {
    "layers": [
        {"layer": "L1_PERCEPTION_EDGE", "name": "Wireless Sensor Network (WSN)", "nodes": 1420, "proto": "IEEE 802.15.4 / Thread / BLE-Mesh", "status": "ACTIVE"},
        {"layer": "L2_NETWORK_GATEWAY", "name": "Industrial Edge Gateways (4x)", "nodes": 4, "proto": "MQTT-SN / CoAP -> TLS 1.3", "status": "SYNCHRONIZED"},
        {"layer": "L3_PROCESSING_SPINE", "name": "SQLite WAL + Frontier Spine", "nodes": 1, "proto": "JSON-RPC 2.0 (:8355) / WAL Queue", "status": "LOCKED_INTACT"},
        {"layer": "L4_APPLICATION_UI", "name": "ASTRA 3D WebGL Command UI", "nodes": 4, "proto": "Ports 8311, 8355, 8088, 8501", "status": "STREAMING"}
    ],
    "wsn_mesh": {
        "topology": "SELF_HEALING_MESH",
        "coordinator": "WSN-COORD-NC68-01",
        "hops_avg": 2.1,
        "packet_delivery_pct": 99.94,
        "duty_cycle_pct": 12.5,
        "clusters": [
            {"id": "WSN-CL-01-THERMAL", "sensors": 480, "parent": "GW-EDGE-01", "rssi_dbm": -54, "state": "MESH_LOCKED"},
            {"id": "WSN-CL-02-POWER-HV", "sensors": 360, "parent": "GW-EDGE-02", "rssi_dbm": -58, "state": "MESH_LOCKED"},
            {"id": "WSN-CL-03-COOLING", "sensors": 340, "parent": "GW-EDGE-03", "rssi_dbm": -61, "state": "MESH_LOCKED"},
            {"id": "WSN-CL-04-SECURITY", "sensors": 240, "parent": "GW-EDGE-04", "rssi_dbm": -56, "state": "MESH_LOCKED"}
        ]
    },
    "cellular_backhaul": {
        "modem": "DUAL-SIM 5G-NR / LTE-M INDUSTRIAL",
        "carrier_primary": "FIRSTNET / BAND-N77",
        "rsrp_dbm": -82,
        "sinr_db": 18.4,
        "rtt_ms": 14.2,
        "sync_mode": "AUTO_HEARTBEAT_60S",
        "last_sync_ts": round(time.time(), 2),
        "buffered_frames": 0
    }
}

def get_iot_wsn_status():
    cb = IOT_WSN["cellular_backhaul"]
    cb["rsrp_dbm"] = -82 + random.choice((-1, 0, 1))
    cb["rtt_ms"] = round(14.2 + random.uniform(-0.6, 0.8), 1)
    return {"ok": True, "iot": IOT_WSN}

def set_wsn_topology(topo="SELF_HEALING_MESH"):
    IOT_WSN["wsn_mesh"]["topology"] = topo
    IOT_WSN["wsn_mesh"]["hops_avg"] = 1.0 if topo == "STAR" else (2.1 if topo == "SELF_HEALING_MESH" else 2.8)
    IOT_WSN["wsn_mesh"]["packet_delivery_pct"] = 99.94 if topo == "SELF_HEALING_MESH" else 98.70
    res = {"ok": True, "topology": topo, "hops_avg": IOT_WSN["wsn_mesh"]["hops_avg"], "pdr_pct": IOT_WSN["wsn_mesh"]["packet_delivery_pct"]}
    WRITE_Q.put((time.time(), 8355, "iot.wsn_topo", json.dumps(res)[:256]))
    return res

def sync_cellular_backhaul(simulate_drop=False):
    cb = IOT_WSN["cellular_backhaul"]
    if simulate_drop:
        cb["sync_mode"] = "CELLULAR_FAILOVER_LTE_M"
        cb["buffered_frames"] = 42
        cb["rtt_ms"] = 38.5
    else:
        cb["sync_mode"] = "AUTO_HEARTBEAT_60S"
        cb["buffered_frames"] = 0
        cb["last_sync_ts"] = round(time.time(), 2)
        cb["rtt_ms"] = 13.8
    res = {"ok": True, "sync_mode": cb["sync_mode"], "buffered_frames": cb["buffered_frames"], "rtt_ms": cb["rtt_ms"]}
    WRITE_Q.put((time.time(), 8355, "iot.cell_sync", json.dumps(res)[:256]))
    return res
