import json, random, time
from vm_index import WRITE_Q

SOC_STATE = {
    "posture": "ISOMETRIC_SOC_ACTIVE",
    "firewall": "ZERO_TRUST_EBPF_FILTER",
    "throughput_gbps": 418.6,
    "pps_millions": 62.4,
    "blocked_ips": 14,
    "brute_force_alerts": [
        {"ts": "15:18:04", "src": "185.220.101.42 (TOR-EXIT)", "vector": "SSH/22 BRUTE-FORCE (480 attempts)", "action": "AUTO_DROP_BLACKHOLE"},
        {"ts": "15:20:51", "src": "45.155.205.91 (EXT-SCAN)", "vector": "JSON-RPC FLOOD PROBE", "action": "RATE_LIMITED_0MS"}
    ],
    "traffic_history": [380, 395, 412, 405, 428, 419, 442, 435, 418, 450, 439, 418]
}

def get_soc_status():
    cur = round(410.0 + random.uniform(-24.0, 48.0), 1)
    SOC_STATE["throughput_gbps"] = cur
    SOC_STATE["pps_millions"] = round(cur * 0.148, 1)
    SOC_STATE["traffic_history"] = SOC_STATE["traffic_history"][1:] + [int(cur)]
    return {"ok": True, "soc": SOC_STATE}

def simulate_brute_force_defense():
    octets = f"{random.randint(45,198)}.{random.randint(12,240)}.{random.randint(1,254)}.{random.randint(2,250)}"
    SOC_STATE["blocked_ips"] += 1
    alert = {
        "ts": time.strftime("%H:%M:%S"),
        "src": f"{octets} (THREAT-FEED)",
        "vector": "CREDENTIAL_STUFFING / SYN_BURST",
        "action": "EBPF_XDP_DROPPED"
    }
    SOC_STATE["brute_force_alerts"].insert(0, alert)
    SOC_STATE["brute_force_alerts"] = SOC_STATE["brute_force_alerts"][:8]
    WRITE_Q.put((time.time(), 8355, "soc.ids_block", json.dumps(alert)[:256]))
    return {"ok": True, "alert": alert, "total_blocked": SOC_STATE["blocked_ips"]}

def export_unified_executive_audit():
    from vm_dcim import get_dcim_state
    from vm_substation import get_substation_status
    from vm_bim import get_bim_status
    from vm_twin_cx import get_twin_cx_status
    from vm_peering_mep import get_peering_and_mep
    from vm_tandem import get_tandem_status
    from vm_infinite import get_infinite_scale
    from vm_guard import run_host_guard, verify_main_baseline
    from vm_iot_wsn import get_iot_wsn_status
    from vm_ecc import get_ecc_status
    from vm_hyperscale_bio import get_hyperscale_bio_status
    from vm_render_uv import get_render_uv_status
    from vm_gis_media import get_gis_media_status

    bundle = {
        "ok": True,
        "schema": "ASTRA_UNIFIED_14_MODULE_EXECUTIVE_AUDIT_V1",
        "issued_ts": round(time.time(), 2),
        "facility_location": "36.1048 N, 79.9352 W (NC-68 / PTI-GSO AIRPORT CORRIDOR, GREENSBORO NC)",
        "modules": {
            "01_soc_security": get_soc_status(),
            "02_host_guard": run_host_guard(auto_heal=False),
            "03_main_baseline": verify_main_baseline(),
            "04_dcim_1gw": get_dcim_state(),
            "05_substation_1gw": get_substation_status(),
            "06_bim_20mw": get_bim_status(),
            "07_twin_cx_l1_l5": get_twin_cx_status(),
            "08_peering_mep": get_peering_and_mep(),
            "09_tandem_lifecycle": get_tandem_status(),
            "10_infinite_10gw": get_infinite_scale(1, 1),
            "11_iot_wsn_cellular": get_iot_wsn_status(),
            "12_ecc_hamming": get_ecc_status(),
            "13_hyperscale_biotech": get_hyperscale_bio_status(),
            "14_render_uv_gis_4k": {"render": get_render_uv_status(), "gis": get_gis_media_status()}
        }
    }
    return bundle
