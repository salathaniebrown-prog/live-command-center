#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path
from vm_mesh_evpn_v1121 import FABRIC_TOPOLOGY, sync_mesh_state
from fabric_tor_eor_v1123 import FABRIC_EDGE_MODEL, sync_fabric_edge
from storage_lvm_prism_v1124 import STORAGE_TOPOLOGY, evaluate_storage_and_trigger
from event_sdwan_orch_v1125 import ORCHESTRATION_FABRIC, sync_orchestration_fabric
from webhook_remediate_v1126 import ingest_webhook
from auto_cache_engine_v1130 import run_cache_cycle

DB = Path.home() / "projects/GIT-BASH/astra_datalab.db"

def handle_rpc(req: dict) -> dict:
    rpc_id = req.get("id", 1)
    method = req.get("method", "")

    if method == "mesh.evpn_status":
        with sqlite3.connect(DB) as conn:
            row = conn.execute(
                "SELECT ts, vni_count, hv_count, sha256 FROM vm_mesh_evpn_log ORDER BY id DESC LIMIT 1"
            ).fetchone()
        res = {"ts": row[0], "vnis": row[1], "hypervisors": row[2], "sha256": row[3]} if row else sync_mesh_state()
        return {"jsonrpc": "2.0", "id": rpc_id, "result": res}

    if method == "mesh.vni_list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": FABRIC_TOPOLOGY.get("vnis")}

    if method == "fabric.edge_status":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": FABRIC_EDGE_MODEL}

    if method == "storage.prism_evaluate":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": evaluate_storage_and_trigger()}

    if method == "orch.sdwan_status":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": sync_orchestration_fabric()}

    if method == "orch.webhook_ingest":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": ingest_webhook(req.get("params", {}))}

    if method == "cache.status":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": run_cache_cycle()}

    if method == "ansible.render_preview":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": render_all_previews()}

    if method == "aap.dispatch_sim":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": run_aap_simulation()}

    if method == "sat.phase_cycle":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": execute_satellite_phases()}

    if method == "dc.global_upgrade":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": upgrade_global_datacenters()}

    if method == "mesh.hypervisor_sync":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": sync_mesh_state()}

    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unknown method: {method}"}}

if __name__ == "__main__":
    raw = sys.argv[1] if len(sys.argv) > 1 else '{"jsonrpc":"2.0","id":1,"method":"mesh.evpn_status"}'
    print(json.dumps(handle_rpc(json.loads(raw))))
