import time, random

FABRIC_STATE = {
    "topology": "FULL-MESH CLOS SPINE-LEAF (NON-BLOCKING 1:1)",
    "spine_leaf": {
        "spine_switches": 8,
        "leaf_switches": 32,
        "active_links": 256,
        "port_speed_gbps": 800,
        "bisection_bw_tbps": 102.4,
        "east_west_utilization_pct": 68.4,
        "hop_latency_ns": 380,
        "routing_protocol": "BGP-EVPN / VXLAN + RoCEv2 PFC",
        "ecmp_balanced": True
    },
    "vxc_circuits": [
        {
            "id": "VXC-GSO-PTI-01",
            "facility": "Greensboro Carrier-Neutral Meet-Me Room -> Piedmont-East",
            "carrier": "Zayo / Lumen Dark Fiber",
            "layer": "Layer 2 Carrier Ethernet (802.1ad Q-in-Q)",
            "bandwidth_gbps": 400,
            "rtt_ms": 1.12,
            "vlan_id": 2104,
            "status": "ACTIVE"
        },
        {
            "id": "VXC-ASH-EQX-02",
            "facility": "Equinix DC11 Ashburn Meet-Me Room",
            "carrier": "Megaport / PacketFabric SDN",
            "layer": "Layer 2 EVPN-VPWS",
            "bandwidth_gbps": 200,
            "rtt_ms": 4.85,
            "vlan_id": 3108,
            "status": "ACTIVE"
        },
        {
            "id": "VXC-CLOUD-ONRAMP-03",
            "facility": "CoreSite / Digital Realty Multi-Cloud Exchange",
            "carrier": "AWS Direct Connect + GCP Interconnect",
            "layer": "Layer 2 BGP-EVPN VXLAN",
            "bandwidth_gbps": 100,
            "rtt_ms": 6.40,
            "vlan_id": 4090,
            "status": "STANDBY"
        }
    ]
}

def handle_fabric_rpc(method: str, params: dict):
    if method == "fabric.status":
        jitter = round(random.uniform(-1.8, 1.8), 1)
        util = round(min(96.0, max(24.0, FABRIC_STATE["spine_leaf"]["east_west_utilization_pct"] + jitter)), 1)
        FABRIC_STATE["spine_leaf"]["east_west_utilization_pct"] = util
        total_vxc_gbps = sum(c["bandwidth_gbps"] for c in FABRIC_STATE["vxc_circuits"] if c["status"] == "ACTIVE")
        return {
            "ok": True,
            "ts": int(time.time()),
            "topology": FABRIC_STATE["topology"],
            "spine_leaf": FABRIC_STATE["spine_leaf"],
            "vxc_circuits": FABRIC_STATE["vxc_circuits"],
            "active_vxc_gbps": total_vxc_gbps
        }
    if method == "fabric.vxc_toggle":
        vxc_id = params.get("id", "VXC-CLOUD-ONRAMP-03")
        for c in FABRIC_STATE["vxc_circuits"]:
            if c["id"] == vxc_id:
                c["status"] = "ACTIVE" if c["status"] != "ACTIVE" else "STANDBY"
                return {"ok": True, "circuit": c}
        return {"ok": False, "error": f"Unknown VXC: {vxc_id}"}
    if method == "fabric.vxc_scale":
        vxc_id = params.get("id", "VXC-GSO-PTI-01")
        bw = int(params.get("bandwidth_gbps", 400))
        for c in FABRIC_STATE["vxc_circuits"]:
            if c["id"] == vxc_id:
                c["bandwidth_gbps"] = bw
                return {"ok": True, "circuit": c}
        return {"ok": False, "error": f"Unknown VXC: {vxc_id}"}
    return None
