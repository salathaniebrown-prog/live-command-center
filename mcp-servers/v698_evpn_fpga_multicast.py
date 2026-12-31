import hashlib, time

EVPN_TYPE2_ROUTES = [
    {"route_type": "TYPE-2-MAC-IP", "vni": 10010, "mac": "02:42:ac:11:00:02", "ip": "10.250.10.2", "vtep": "10.250.255.11", "seq": 1, "arp_suppressed": True},
    {"route_type": "TYPE-2-MAC-IP", "vni": 10020, "mac": "02:42:ac:11:00:11", "ip": "10.250.20.11", "vtep": "10.250.255.12", "seq": 1, "arp_suppressed": True},
    {"route_type": "TYPE-3-IMET", "vni": 10030, "mcast_group": "239.250.10.1", "vtep": "10.250.255.22", "pim_mode": "PIM-SSM-IGMPv3"},
]

KERNEL_BYPASS_PROFILE = {
    "datapath": "DPDK_24_11_PMD + AF_XDP_ZERO_COPY",
    "hugepages": "32 x 1GB (isolcpus=2-15 nohz_full=2-15 rcu_nocbs=2-15)",
    "nic_offload": "SR-IOV VF + Hardware Timestamping (PTP IEEE-1588v2)",
    "fpga_pipeline": {
        "board": "AMD/Xilinx Alveo U250 Cut-Through Orderbook & Risk Core",
        "wire_to_wire_ns": 420,
        "pre_trade_risk_ns": 85,
        "pci_gen5_dma": "ACTIVE_ZERO_COPY",
    },
    "multicast_stream": {
        "group": "239.250.10.1:14789",
        "protocol": "PIM-SSM (Source-Specific Multicast) over VXLAN",
        "fanout_efficiency": "1x Packet -> 64 Racks (98.4% East-West Bandwidth Saved)",
        "jitter_us": 1.4,
    },
}

def advertise_evpn_type2(vni=10010, mac="02:42:ac:11:00:99", ip="10.250.10.99", target_vtep="10.250.255.22"):
    vni_i = int(vni)
    mac_s = str(mac).lower().strip()
    existing = next((r for r in EVPN_TYPE2_ROUTES if r.get("mac") == mac_s and r.get("vni") == vni_i), None)
    if existing:
        existing["vtep"] = target_vtep
        existing["seq"] += 1
        rec = existing
    else:
        rec = {"route_type": "TYPE-2-MAC-IP", "vni": vni_i, "mac": mac_s, "ip": ip, "vtep": target_vtep, "seq": 1, "arp_suppressed": True}
        EVPN_TYPE2_ROUTES.append(rec)
    nlri_hash = hashlib.sha256(f"{vni_i}|{mac_s}|{ip}|{target_vtep}|{rec['seq']}".encode()).hexdigest()[:24]
    return {"ok": True, "nlri_hash": nlri_hash, "route": rec, "mobility_convergence_ms": 1.8}

def get_evpn_fpga_state():
    return {
        "ok": True,
        "version": "v698",
        "control_plane": "BGP_EVPN_RFC7432_ROUTE_REFLECTOR",
        "type2_table_size": len(EVPN_TYPE2_ROUTES),
        "routes": EVPN_TYPE2_ROUTES,
        "acceleration": KERNEL_BYPASS_PROFILE,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
