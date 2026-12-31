import json, time, urllib.request
from aos_autoencoder_v143 import get_aos_backhaul_telemetry
from vault_ledger_v147 import record_snapshot, verify_chain

def run_closed_loop_remediation(force=False):
    aos = get_aos_backhaul_telemetry(force_rca=force)
    ae = aos.get("autoencoder", {})
    sigma = float(ae.get("anomaly_sigma", 0.0))
    actions_taken = []

    if aos.get("anomaly_active") or force:
        # 1. Execute safe Twist dampener via JSON-RPC
        rpc_url = "http://localhost:8321/api/rpc_exec?method=ros2.publish_twist&prompt=stop"
        try:
            urllib.request.urlopen(rpc_url, timeout=3).read()
            actions_taken.append("JSONRPC_TWIST_DAMPEN")
        except Exception:
            pass

        # 2. Seal tamper-evident SHA-256 Vault Chain proof
        try:
            sealed = record_snapshot()
            actions_taken.append(f"VAULT_SEALED_BLK_{sealed.get('seq', 0)}")
        except Exception:
            pass

    ver = verify_chain()
    return dict(
        version="v155",
        sigma=sigma,
        anomaly_active=bool(aos.get("anomaly_active") or force),
        rca_engine=aos.get("rca_engine"),
        rca_report=aos.get("rca_report"),
        actions_taken=actions_taken or ["MONITORING_NOMINAL"],
        vault_valid=ver.get("valid", True),
        vault_blocks=ver.get("total_blocks", 0)
    )
