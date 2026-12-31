#!/usr/bin/env python3
import hashlib, json, os, sqlite3, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
DB = BASE / "astra_datalab.db"
OUT = BASE / "telemetry/vm_mesh"
OUT.mkdir(parents=True, exist_ok=True)

FABRIC_TOPOLOGY = {
    "asn_spine": 65000,
    "anycast_vtep_ip": "10.255.0.1",
    "mtu_underlay": 9216,
    "vnis": [
        {"vni": 10010, "vlan": 10, "tier": "L2-VM-Mesh", "subnet": "10.10.10.0/24", "vrf": "VRF-CORE"},
        {"vni": 10020, "vlan": 20, "tier": "L2-GPU-Fabric", "subnet": "10.10.20.0/24", "vrf": "VRF-AI"},
        {"vni": 50001, "vlan": 501, "tier": "L3-EVPN-Type5", "subnet": "172.16.0.0/16", "vrf": "VRF-MCP"},
    ],
    "hypervisors": [
        {"node": "hv-kvm-01", "role": "compute-gpu", "vtep": "10.255.1.11", "vms": 64, "state": "ACTIVE"},
        {"node": "hv-kvm-02", "role": "compute-gpu", "vtep": "10.255.1.12", "vms": 64, "state": "ACTIVE"},
        {"node": "termux-edge-01", "role": "mcp-orchestrator", "vtep": "10.255.1.99", "vms": 18, "state": "ACTIVE"},
    ],
}

def sync_mesh_state():
    ts = int(time.time())
    payload = {"ts": ts, "protocol": "VXLAN/BGP-EVPN", "topology": FABRIC_TOPOLOGY}
    raw = json.dumps(payload, sort_keys=True).encode()
    digest = hashlib.sha256(raw).hexdigest()
    payload["sha256"] = digest

    with sqlite3.connect(DB, timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""CREATE TABLE IF NOT EXISTS vm_mesh_evpn_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, vni_count INTEGER, hv_count INTEGER, sha256 TEXT
        )""")
        conn.execute("INSERT INTO vm_mesh_evpn_log (ts, vni_count, hv_count, sha256) VALUES (?, ?, ?, ?)",
                     (ts, len(FABRIC_TOPOLOGY["vnis"]), len(FABRIC_TOPOLOGY["hypervisors"]), digest))

    snap = OUT / f"evpn_mesh_{ts}.json"
    snap.write_text(json.dumps(payload, indent=2))
    for old in sorted(OUT.glob("evpn_mesh_*.json"))[:-200]:
        old.unlink(missing_ok=True)
    return {"status": "SYNCED", "sha256": digest[:16], "vnis": len(FABRIC_TOPOLOGY["vnis"])}

if __name__ == "__main__":
    print(json.dumps(sync_mesh_state()))
