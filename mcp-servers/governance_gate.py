import hashlib, json, os, time
from pathlib import Path

BASE = Path("/data/data/com.termux/files/home/projects/GIT-BASH")
GOV_DIR = BASE / "governance"
GOV_DIR.mkdir(parents=True, exist_ok=True)
LEDGER = GOV_DIR / "governance_ledger.ndjson"
POLICY_FILE = GOV_DIR / "policy_v261.json"

POLICY = {
    "version": "GOV-V261.1",
    "ram_floor_mb": 450,
    "max_pm2_procs": 4,
    "local_only_git": True,
    "smoke_tests_enabled": False,
    "controllers": {
        "C1_ingestion": "ACTIVE",
        "C2_chronicle_sha256": "ENFORCED",
        "C3_operator_gate": "LOCAL_OWNER_ONLY"
    }
}
POLICY_FILE.write_text(json.dumps(POLICY, indent=2))

def seal_event(action: str, target: str, status: str = "APPROVED"):
    prev_hash = "0" * 64
    if LEDGER.exists():
        lines = LEDGER.read_text(errors="ignore").splitlines()
        if lines:
            try:
                prev_hash = json.loads(lines[-1]).get("hash", prev_hash)
            except Exception:
                pass
    payload = {
        "ts": round(time.time(), 3),
        "action": action,
        "target": target,
        "status": status,
        "prev_hash": prev_hash
    }
    raw = json.dumps(payload, sort_keys=True).encode()
    payload["hash"] = hashlib.sha256(raw).hexdigest()
    with LEDGER.open("a") as fp:
        fp.write(json.dumps(payload) + "\n")
    return payload

if __name__ == "__main__":
    # Audit all static v261+ JS modules and seal baseline hashes
    manifest = {}
    for js in sorted((BASE / "static").glob("v2*.js")):
        manifest[js.name] = hashlib.sha256(js.read_bytes()).hexdigest()[:16]
    (GOV_DIR / "module_hashes.json").write_text(json.dumps(manifest, indent=2))
    rec = seal_event("GOVERNANCE_UPGRADE", f"{len(manifest)}_modules_sealed")
    print("[GOV OK]", json.dumps(rec))
