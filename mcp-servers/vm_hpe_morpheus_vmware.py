import time, uuid
from datetime import datetime, timezone

def get_enterprise_cloud_stack():
    now = datetime.now(timezone.utc).isoformat()
    return {
        "ok": True,
        "timestamp": now,
        "hpe_private_cloud_morpheus": {
            "platform": "HPE Private Cloud Enterprise + Morpheus CMP",
            "orchestration": "Multi-Cloud Self-Service Provisioning & Policy Engine",
            "compute_fabric": {
                "blades": "HPE Synergy 480 Gen11 (Dual Xeon / EPYC)",
                "gpu_nodes": "HPE Cray XD670 / ProLiant DL380a H100-NVL",
                "hypervisor_pools": ["HPE VM Essentials (KVM)", "vSphere 8.0 U3", "Bare-Metal Ironic"],
            },
            "morpheus_automation": {
                "catalog_blueprints": 42,
                "active_vms": 184,
                "terraform_ansible_pipelines": "SYNCED",
                "finops_showback": "ACTIVE",
                "provisioning_sla_sec": 38,
            },
            "storage_fabric": "HPE Alletra Storage MP (NVMe-oF / 100GbE RoCEv2)",
        },
        "vmware_enterprise_stack": {
            "suite": "VMware Cloud Foundation (VCF 5.2) // vSphere + vSAN ESA + NSX",
            "vsphere_compute": {
                "vcenter": "vCenter Server 8.0 U3 HA",
                "esxi_hosts": 32,
                "total_vcpu": 4096,
                "ram_tb": 32.0,
                "drs_ha_mode": "FULLY_AUTOMATED_N+2",
                "vmotion_rtt_ms": 0.42,
            },
            "vsan_storage": {
                "architecture": "vSAN 8 Express Storage Architecture (ESA)",
                "raw_nvme_pb": 1.44,
                "usable_raid6_pb": 0.96,
                "dedup_compression_ratio": "2.4x",
                "iops_read_write": "1.85M / 740K",
                "disk_latency_ms": 0.19,
            },
            "nsx_sdn": {
                "overlay": "Geneve TEP + Distributed Firewall (DFW)",
                "microsegmentation": "ENFORCED_ZERO_TRUST",
            },
        },
    }

def handle_enterprise_cloud_rpc(method, params=None):
    params = params or {}
    if method in ("cloud.enterprise", "hpe.morpheus", "vmware.vsan", "cloud.status"):
        return get_enterprise_cloud_stack()
    if method == "cloud.provision":
        return {
            "ok": True,
            "job_id": str(uuid.uuid4()),
            "target": params.get("stack", "HPE-Morpheus-vSphere-ESA"),
            "workload": params.get("name", "astra-ai-worker-vm"),
            "state": "PROVISIONED",
            "ts": int(time.time()),
        }
    return None

import random as _rnd

_STATE = {
    "active_vms": 184,
    "drs_score_pct": 98.4,
    "vmotion_migrations": 12,
    "recent_jobs": [],
}

_orig_cloud_stack = get_enterprise_cloud_stack
def get_enterprise_cloud_stack():
    data = _orig_cloud_stack()
    data["hpe_private_cloud_morpheus"]["morpheus_automation"]["active_vms"] = _STATE["active_vms"]
    data["vmware_enterprise_stack"]["vsphere_compute"]["drs_balance_pct"] = _STATE["drs_score_pct"]
    data["vmware_enterprise_stack"]["vsphere_compute"]["vmotion_migrations"] = _STATE["vmotion_migrations"]
    data["recent_jobs"] = _STATE["recent_jobs"][-5:]
    return data

_orig_cloud_rpc = handle_enterprise_cloud_rpc
def handle_enterprise_cloud_rpc(method, params=None):
    params = params or {}
    if method == "cloud.provision":
        _STATE["active_vms"] += 1
        job = {
            "job_id": str(uuid.uuid4())[:13],
            "action": "MORPHEUS_PROVISION_VM",
            "stack": params.get("stack", "HPE-Synergy-vSphere8-vSAN-ESA"),
            "name": params.get("name", f"astra-gpu-node-{_STATE['active_vms']}"),
            "vcpu": int(params.get("vcpu", 32)),
            "ram_gb": int(params.get("ram_gb", 256)),
            "nvme_tb": float(params.get("nvme_tb", 2.0)),
            "state": "DEPLOYED_READY",
            "ts": int(time.time()),
        }
        _STATE["recent_jobs"].append(job)
        return {"ok": True, "active_vms": _STATE["active_vms"], "job": job}
    if method == "cloud.rebalance":
        _STATE["vmotion_migrations"] += _rnd.randint(2, 5)
        _STATE["drs_score_pct"] = round(min(99.9, _STATE["drs_score_pct"] + _rnd.uniform(0.2, 0.6)), 2)
        ev = {
            "job_id": str(uuid.uuid4())[:13],
            "action": "VSPHERE_DRS_VMOTION_REBALANCE",
            "drs_balance_pct": _STATE["drs_score_pct"],
            "vmotion_migrations": _STATE["vmotion_migrations"],
            "vsan_resync_ms": round(_rnd.uniform(0.14, 0.24), 2),
            "state": "BALANCED",
            "ts": int(time.time()),
        }
        _STATE["recent_jobs"].append(ev)
        return {"ok": True, "rebalance": ev}
    return _orig_cloud_rpc(method, params)

import json as _js, pathlib as _pl, sqlite3 as _sq

_DB_PATH = _pl.Path.home() / "projects/GIT-BASH/telemetry/astra_datalab.db"

def _db_conn():
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = _sq.connect(str(_DB_PATH), timeout=30.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("PRAGMA busy_timeout=30000;")
    con.execute("""
        CREATE TABLE IF NOT EXISTS enterprise_cloud_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            active_vms INTEGER NOT NULL,
            drs_score_pct REAL NOT NULL,
            vmotion_migrations INTEGER NOT NULL
        );
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS enterprise_cloud_jobs (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL,
            action TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            ts INTEGER NOT NULL
        );
    """)
    con.execute("""
        INSERT OR IGNORE INTO enterprise_cloud_state (id, active_vms, drs_score_pct, vmotion_migrations)
        VALUES (1, 184, 98.4, 12);
    """)
    con.commit()
    return con

def _load_db_state():
    try:
        con = _db_conn()
        row = con.execute("SELECT active_vms, drs_score_pct, vmotion_migrations FROM enterprise_cloud_state WHERE id=1").fetchone()
        if row:
            _STATE["active_vms"], _STATE["drs_score_pct"], _STATE["vmotion_migrations"] = int(row[0]), float(row[1]), int(row[2])
        jobs = con.execute("SELECT payload_json FROM enterprise_cloud_jobs ORDER BY seq DESC LIMIT 5").fetchall()
        _STATE["recent_jobs"] = [_js.loads(r[0]) for r in reversed(jobs)]
        con.close()
    except Exception:
        pass

def _save_db_state(job_obj=None):
    try:
        con = _db_conn()
        con.execute(
            "UPDATE enterprise_cloud_state SET active_vms=?, drs_score_pct=?, vmotion_migrations=? WHERE id=1",
            (_STATE["active_vms"], _STATE["drs_score_pct"], _STATE["vmotion_migrations"]),
        )
        if job_obj:
            con.execute(
                "INSERT INTO enterprise_cloud_jobs (job_id, action, payload_json, ts) VALUES (?, ?, ?, ?)",
                (job_obj["job_id"], job_obj["action"], _js.dumps(job_obj), int(job_obj["ts"])),
            )
            con.execute("DELETE FROM enterprise_cloud_jobs WHERE seq NOT IN (SELECT seq FROM enterprise_cloud_jobs ORDER BY seq DESC LIMIT 100)")
        con.commit()
        con.close()
    except Exception:
        pass

_load_db_state()

_prev_cloud_rpc = handle_enterprise_cloud_rpc
def handle_enterprise_cloud_rpc(method, params=None):
    _load_db_state()
    res = _prev_cloud_rpc(method, params)
    if method == "cloud.provision" and res and res.get("ok"):
        _save_db_state(res.get("job"))
    elif method == "cloud.rebalance" and res and res.get("ok"):
        _save_db_state(res.get("rebalance"))
    return res

def get_sqlite_wal_tail(limit=5):
    try:
        con = _db_conn()
        rows = con.execute(
            "SELECT seq, job_id, action, payload_json FROM enterprise_cloud_jobs ORDER BY seq DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        wal_path = _pl.Path(str(_DB_PATH) + "-wal")
        wal_kb = round(wal_path.stat().st_size / 1024.0, 1) if wal_path.exists() else 0.0
        con.close()
        return {
            "ok": True,
            "db": "astra_datalab.db",
            "wal_kb": wal_kb,
            "rows": [
                {"seq": r[0], "job_id": r[1], "action": r[2], "detail": _js.loads(r[3])}
                for r in rows
            ],
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "rows": []}

_prev_wal_rpc = handle_enterprise_cloud_rpc
def handle_enterprise_cloud_rpc(method, params=None):
    params = params or {}
    if method == "cloud.wal_tail":
        return get_sqlite_wal_tail(limit=int(params.get("limit", 5)))
    return _prev_wal_rpc(method, params)
