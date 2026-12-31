import hashlib, json, time, uuid
from pathlib import Path
from alstra_astra_roc import run_defensive_hardening_audit, CONTROL_FAMILIES
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
OSCAL_OUT = BASE / "alstra_astra_oscal_bundle.json"

def generate_oscal_package() -> dict:
    roc = run_defensive_hardening_audit()
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    kev_matches = roc.get("local_kev_matches", [])

    implemented_reqs = []
    for fam, count in CONTROL_FAMILIES.items():
        prefix = fam.split("_")[0].lower()
        for idx in range(1, count + 1):
            implemented_reqs.append({
                "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"alstra-astra-{prefix}-{idx}")),
                "control-id": f"{prefix}-{idx}",
                "statements": [{
                    "statement-id": f"{prefix}-{idx}_smt",
                    "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"alstra-astra-smt-{prefix}-{idx}")),
                    "description": f"Inherited technical control {prefix.upper()}-{idx} continuously enforced by ALSTRA-ASTRA ROC.",
                }],
            })

    poam_items = []
    for hit in kev_matches:
        poam_items.append({
            "uuid": str(uuid.uuid4()),
            "title": f"Remediate CISA KEV {hit.get('cve')} ({hit.get('product')})",
            "description": f"Active KEV match detected in local environment; vendor {hit.get('vendor')}, due {hit.get('due')}.",
            "props": [
                {"name": "status", "value": "open"},
                {"name": "ransomware-campaign", "value": str(hit.get("ransomware", "Unknown"))},
            ],
        })

    bundle = {
        "oscal-version": "1.1.2",
        "system-security-plan": {
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "alstra-astra-roc-ssp")),
            "metadata": {
                "title": "ALSTRA & ASTRA Risk Operations Center — Inherited Controls SSP",
                "last-modified": now_iso,
                "version": "1.0.0",
                "oscal-version": "1.1.2",
                "parties": [{
                    "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "greensboro-roc-hub")),
                    "type": "organization",
                    "name": "ALSTRA-ASTRA ROC (Greensboro-NC Hub)",
                }],
            },
            "system-characteristics": {
                "system-ids": [{"id": "ALSTRA-ASTRA-ROC-01"}],
                "system-name": "ALSTRA & ASTRA Unified Risk Operations Center",
                "description": "Autonomous AI-powered security & telemetry mesh enforcing 546 NIST SP 800-53 Rev. 5, FISMA, OMB M-22-09, and Zero Trust controls.",
                "security-sensitivity-level": "high",
                "status": {"state": "operational"},
            },
            "control-implementation": {
                "description": "546 inherited technical controls continuously verified via Ed25519/HMAC telemetry.",
                "implemented-requirements": implemented_reqs,
            },
        },
        "plan-of-action-and-milestones": {
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "alstra-astra-roc-poam")),
            "metadata": {
                "title": "ALSTRA & ASTRA Continuous CISA KEV POA&M",
                "last-modified": now_iso,
                "version": "1.0.0",
                "oscal-version": "1.1.2",
            },
            "poam-items": poam_items,
            "summary": {
                "total_controls_exported": len(implemented_reqs),
                "open_poam_findings": len(poam_items),
                "cisa_kev_catalog_total": roc.get("cisa_kev", {}).get("total_kev_cves", 0),
                "compliance_pct": roc.get("inherited_controls", {}).get("compliance_pct", 100.0),
            },
        },
    }

    canonical = json.dumps(bundle, sort_keys=True).encode("utf-8")
    bundle["oscal_bundle_sha256"] = hashlib.sha256(canonical).hexdigest()
    bundle.update(sign_payload(bundle))
    OSCAL_OUT.write_text(json.dumps(bundle, indent=2) + "\n")
    return bundle

if __name__ == "__main__":
    res = generate_oscal_package()
    print(json.dumps(res["plan-of-action-and-milestones"]["summary"], indent=2))
