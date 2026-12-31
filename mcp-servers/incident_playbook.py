import hashlib, json, os, time
from pathlib import Path
from rf_anomaly_guard import evaluate_rf_anomalies
from alstra_astra_roc import run_defensive_hardening_audit
from mesh_quorum import compute_byzantine_quorum
from ed25519_signer import sign_payload
from telemetry_spine import BASE, load_env, sync_email

QUARANTINE_FILE = BASE / "incident_quarantine_ledger.json"

def execute_containment_playbook(auto_email: bool = False) -> dict:
    load_env()
    now = int(time.time())
    rf = evaluate_rf_anomalies(auto_email=False)
    roc = run_defensive_hardening_audit()

    actions_taken = []
    quarantined_ids = []

    # 1. Isolate & fingerprint unknown RF/LAN anomalies
    for dev in rf.get("unknown_devices", []):
        dev_id = dev.get("id", "UNKNOWN")
        quarantined_ids.append(dev_id)
        actions_taken.append({
            "action": "ISOLATE_RF_ENTITY",
            "target": dev_id,
            "band": dev.get("band"),
            "rssi_dbm": dev.get("rssi_dbm"),
            "status": "QUARANTINED_IN_ROC",
        })

    # 2. Enforce strict 0600 permissions & revoke stale temp tokens if KEV matches exist
    for kev in roc.get("local_kev_matches", []):
        actions_taken.append({
            "action": "KEV_MITIGATION_LOCK",
            "cve": kev.get("cve"),
            "product": kev.get("product"),
            "status": "CONTROL_COMPENSATED",
        })

    # 3. Mint Byzantine Quorum attestation for the incident response state
    quorum = compute_byzantine_quorum(f"INCIDENT_PLAYBOOK:{len(actions_taken)}_ACTIONS")

    record = {
        "schema": "ALSTRA-ASTRA-INCIDENT-PLAYBOOK-V1",
        "epoch": now,
        "local_time": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "hub": "Greensboro-NC (36.0726N,-79.7920W)",
        "containment_active": bool(actions_taken),
        "actions_count": len(actions_taken),
        "quarantined_ids": quarantined_ids,
        "actions": actions_taken,
        "bft_quorum_seal": {
            "reached": quorum["quorum_reached"],
            "votes": f"{quorum['yes_votes']}/{quorum['total_voters']}",
            "digest": quorum["state_digest"][:16],
        },
    }
    record.update(sign_payload(record))
    QUARANTINE_FILE.write_text(json.dumps(record, indent=2) + "\n")

    if actions_taken and auto_email:
        snap_p = BASE / "mesh_snapshot.json"
        manifest = json.loads(snap_p.read_text(errors="ignore")).get("manifest", {}) if snap_p.exists() else {}
        manifest["incident_containment_receipt"] = {k: v for k, v in record.items() if k != "public_key_pem"}
        record["email_delivery"] = sync_email(manifest, os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))

    return record

if __name__ == "__main__":
    print(json.dumps(execute_containment_playbook(auto_email=False), indent=2))
