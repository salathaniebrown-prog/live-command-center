import json, os, time
from pathlib import Path
from rf_proximity_radar import scan_rf_proximity
from mesh_quorum import compute_byzantine_quorum
from ed25519_signer import sign_payload
from telemetry_spine import BASE, load_env, sync_email

BASELINE_FILE = BASE / "rf_known_baseline.json"
ALERT_FILE = BASE / "rf_anomaly_alert.json"

def evaluate_rf_anomalies(auto_email: bool = False) -> dict:
    load_env()
    radar = scan_rf_proximity()
    blips = radar.get("blips", [])
    current_ids = {b["id"]: b for b in blips}

    if not BASELINE_FILE.exists():
        BASELINE_FILE.write_text(json.dumps({"locked_epoch": int(time.time()), "known_ids": sorted(current_ids.keys())}, indent=2) + "\n")
        return {"ok": True, "status": "BASELINE_INITIALIZED", "known_count": len(current_ids), "unknown": []}

    base_data = json.loads(BASELINE_FILE.read_text(errors="ignore"))
    known = set(base_data.get("known_ids", []))
    unknown = [b for bid, b in current_ids.items() if bid not in known]

    res = {
        "schema": "GIT-BASH-RF-ANOMALY-GUARD-V1",
        "epoch": int(time.time()),
        "hub": "Greensboro-NC (36.0726N,-79.7920W)",
        "anomaly_detected": bool(unknown),
        "unknown_count": len(unknown),
        "unknown_devices": unknown,
    }

    if unknown:
        quorum = compute_byzantine_quorum(f"RF_INTRUSION_ALERT:{len(unknown)}_UNKNOWN")
        res["quorum_seal"] = {"reached": quorum["quorum_reached"], "digest": quorum["state_digest"][:16]}
        res.update(sign_payload(res))
        ALERT_FILE.write_text(json.dumps(res, indent=2) + "\n")
        if auto_email:
            snap_p = BASE / "mesh_snapshot.json"
            manifest = json.loads(snap_p.read_text(errors="ignore")).get("manifest", {}) if snap_p.exists() else {}
            manifest["rf_anomaly_alert"] = {k: v for k, v in res.items() if k != "public_key_pem"}
            res["email_sync"] = sync_email(manifest, os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))
    else:
        res.update(sign_payload(res))

    return res


def reset_rf_baseline() -> dict:
    BASELINE_FILE.unlink(missing_ok=True)
    ALERT_FILE.unlink(missing_ok=True)
    return evaluate_rf_anomalies(auto_email=False)

if __name__ == "__main__":
    print(json.dumps(evaluate_rf_anomalies(auto_email=False), indent=2))
