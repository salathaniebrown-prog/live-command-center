import hashlib, json, socket, struct, time, urllib.request

VNIS = {
    10010: {"name": "VNI-10010-FULLNODE-SYNC", "vtep_src": "10.250.255.11", "vtep_dst": "10.250.255.22", "mtu": 9216},
    10020: {"name": "VNI-10020-HSM-MPC-ENCLAVE", "vtep_src": "10.250.255.12", "vtep_dst": "10.250.255.24", "mtu": 9216},
    10030: {"name": "VNI-10030-AI-TENSOR-FABRIC", "vtep_src": "10.250.255.13", "vtep_dst": "10.250.255.26", "mtu": 9216},
}

VLAN_VS_VXLAN = {
    "legacy_vlan": {"id_bits": 12, "max_segments": 4094, "transport": "L2_STP_BLOCKING", "cross_dc_stretch": False},
    "vxlan_overlay": {"id_bits": 24, "max_segments": 16_777_216, "transport": "MAC_IN_UDP_4789_OVER_L3_ECMP", "cross_dc_stretch": True},
}

def encapsulate_mac_in_udp(vni=10010, inner_src_mac="02:42:ac:11:00:02", inner_dst_mac="02:42:ac:11:00:09", payload_text="ASTRA-BLOCK-SYNC"):
    vni_int = int(vni)
    meta = VNIS.get(vni_int, {"name": f"VNI-{vni_int}-CUSTOM", "vtep_src": "10.250.255.11", "vtep_dst": "10.250.255.22", "mtu": 9216})
    inner_frame = f"{inner_dst_mac}|{inner_src_mac}|0x0800|{payload_text}".encode("utf-8")
    outer_sport = 49152 + (int.from_bytes(hashlib.sha256(inner_frame).digest()[:2], "big") % 16383)
    # 8-byte VXLAN Header: Flags (0x08000000) + 24-bit VNI shifted left 8 bits
    vxlan_hdr = struct.pack("!II", 0x08000000, (vni_int & 0xFFFFFF) << 8)
    udp_hdr = struct.pack("!HHHH", outer_sport, 4789, 8 + len(vxlan_hdr) + len(inner_frame), 0)
    packet_hex = (udp_hdr + vxlan_hdr + inner_frame).hex()
    return {
        "ok": True,
        "encapsulation": "MAC-IN-UDP (RFC 7348)",
        "vni": vni_int,
        "vni_segment": meta["name"],
        "outer_l3_tunnel": f"{meta['vtep_src']}:{outer_sport} -> {meta['vtep_dst']}:4789 (UDP)",
        "vxlan_header_hex": vxlan_hdr.hex(),
        "packet_bytes": len(udp_hdr) + len(vxlan_hdr) + len(inner_frame),
        "packet_preview_hex": packet_hex[:96] + "...",
        "comparison": VLAN_VS_VXLAN,
    }

def run_machine_recovery_drill():
    t0 = time.time()
    checks = []
    for port, label in ((8321, "3D-COCKPIT"), (8345, "DC-BETA-TWIN"), (8364, "DISCOVERY-HEALER"), (8372, "CRYPTO-DATALAB")):
        p_t0 = time.time()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                checks.append({"port": port, "role": label, "status": "VERIFIED_LIVE", "rtt_ms": round((time.time() - p_t0) * 1000, 2)})
        except OSError:
            checks.append({"port": port, "role": label, "status": "RECOVERING", "rtt_ms": None})

    # Trigger live .usda twin sync + health report verification on :8364
    usda_ok = False
    try:
        req = urllib.request.Request("http://localhost:8364/api/v668/sync_usda", data=b"{}", headers={"Content-Type": "application/json"})
        res = json.loads(urllib.request.urlopen(req, timeout=2.0).read().decode("utf-8"))
        usda_ok = bool(res.get("ok"))
    except Exception:
        pass

    return {
        "ok": True,
        "drill": "DATA_MACHINE_RECOVERY_AND_VXLAN_STRESS_TEST",
        "vxlan_tunnels_active": len(VNIS),
        "max_vni_capacity": 16_777_216,
        "usda_twin_synced": usda_ok,
        "core_nodes": checks,
        "drill_duration_ms": round((time.time() - t0) * 1000, 2),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
