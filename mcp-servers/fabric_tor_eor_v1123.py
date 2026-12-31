#!/usr/bin/env python3
import hashlib, json, sqlite3, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
DB = BASE / "astra_datalab.db"
OUT = BASE / "telemetry/vm_mesh"
OUT.mkdir(parents=True, exist_ok=True)

FABRIC_EDGE_MODEL = {
    "virtualization_pool": {
        "hypervisor": "KVM/QEMU-Type1 + Termux-MCP-Edge",
        "vcpu_total": 512,
        "vcpu_allocated": 384,
        "ram_gb_total": 2048,
        "ram_gb_allocated": 1536,
        "provisioning_sla_sec": 4.2,
    },
    "physical_fabric": {
        "architecture": "2-Tier Clos Spine-Leaf",
        "spines": [{"id": "SPINE-01", "ports": "32x400GbE QSFP-DD"}, {"id": "SPINE-02", "ports": "32x400GbE QSFP-DD"}],
        "vteps": ["10.255.1.11", "10.255.1.12", "10.255.1.99"],
        "encapsulation": "VXLAN-UDP-4789",
    },
    "edge_cabling": [
        {"row": "ROW-A", "topology": "ToR (Top-of-Rack)", "uplink": "4x100GbE DAC/AOC", "port_density": "48x25GbE SFP28", "airflow": "Front-to-Rear Cold-Aisle (21.4C)"},
        {"row": "ROW-B", "topology": "EoR (End-of-Row)", "uplink": "8x400GbE SMF-MPO", "port_density": "288x25GbE Modular", "airflow": "Hot-Aisle Containment (34.8C Exhaust)"},
    ],
}

def sync_fabric_edge():
    ts = int(time.time())
    payload = {"ts": ts, "version": "v1123", "fabric": FABRIC_EDGE_MODEL}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    payload["sha256"] = digest

    with sqlite3.connect(DB, timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""CREATE TABLE IF NOT EXISTS fabric_tor_eor_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, vcpu_util_pct REAL, edge_rows INTEGER, sha256 TEXT
        )""")
        vp = FABRIC_EDGE_MODEL["virtualization_pool"]
        util = round((vp["vcpu_allocated"] / vp["vcpu_total"]) * 100, 1)
        conn.execute("INSERT INTO fabric_tor_eor_log (ts, vcpu_util_pct, edge_rows, sha256) VALUES (?, ?, ?, ?)",
                     (ts, util, len(FABRIC_EDGE_MODEL["edge_cabling"]), digest))

    (OUT / f"fabric_edge_{ts}.json").write_text(json.dumps(payload, indent=2))
    for old in sorted(OUT.glob("fabric_edge_*.json"))[:-200]:
        old.unlink(missing_ok=True)
    return {"status": "SYNCED", "vcpu_util_pct": util, "sha256": digest[:16]}

if __name__ == "__main__":
    print(json.dumps(sync_fabric_edge()))
