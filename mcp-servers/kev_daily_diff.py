import json, os, time
from pathlib import Path
from kev_inspector import _load_full_kev
from ed25519_signer import sign_payload
from telemetry_spine import BASE, load_env, sync_email

SEEN_FILE = BASE / "kev_seen_cves.json"
DIFF_OUT = BASE / "kev_daily_diff_report.json"

def run_kev_daily_diff(auto_email: bool = False) -> dict:
    load_env()
    catalog = _load_full_kev()
    vulns = catalog.get("vulnerabilities", [])
    all_ids = [str(v.get("cveID")) for v in vulns if v.get("cveID")]

    if not SEEN_FILE.exists():
        SEEN_FILE.write_text(json.dumps({"initialized_epoch": int(time.time()), "seen_cves": all_ids}, indent=2) + "\n")
        latest_3 = [
            {"cve": v.get("cveID"), "vendor": v.get("vendorProject"), "product": v.get("product"), "due": v.get("dueDate")}
            for v in vulns[-3:]
        ]
        res = {
            "schema": "ALSTRA-ASTRA-KEV-DIFF-V1",
            "epoch": int(time.time()),
            "status": "BASELINE_LOCKED",
            "total_tracked": len(all_ids),
            "new_cves_count": 0,
            "latest_sample": latest_3,
        }
        res.update(sign_payload(res))
        DIFF_OUT.write_text(json.dumps(res, indent=2) + "\n")
        return res

    seen_data = json.loads(SEEN_FILE.read_text(errors="ignore"))
    seen_set = set(seen_data.get("seen_cves", []))
    new_entries = [
        {
            "cve": v.get("cveID"),
            "vendor": v.get("vendorProject"),
            "product": v.get("product"),
            "title": v.get("vulnerabilityName"),
            "added": v.get("dateAdded"),
            "due": v.get("dueDate"),
            "ransomware": v.get("knownRansomwareCampaignUse"),
        }
        for v in vulns
        if str(v.get("cveID")) not in seen_set
    ]

    if new_entries:
        SEEN_FILE.write_text(json.dumps({"updated_epoch": int(time.time()), "seen_cves": all_ids}, indent=2) + "\n")

    res = {
        "schema": "ALSTRA-ASTRA-KEV-DIFF-V1",
        "epoch": int(time.time()),
        "status": "NEW_KEV_DETECTED" if new_entries else "NO_NEW_CVES",
        "total_tracked": len(all_ids),
        "new_cves_count": len(new_entries),
        "new_advisories": new_entries,
    }
    res.update(sign_payload(res))
    DIFF_OUT.write_text(json.dumps(res, indent=2) + "\n")

    if new_entries and auto_email:
        snap_p = BASE / "mesh_snapshot.json"
        manifest = json.loads(snap_p.read_text(errors="ignore")).get("manifest", {}) if snap_p.exists() else {}
        manifest["cisa_kev_new_advisories"] = {k: v for k, v in res.items() if k != "public_key_pem"}
        res["email_delivery"] = sync_email(manifest, os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))

    return res

if __name__ == "__main__":
    print(json.dumps(run_kev_daily_diff(auto_email=False), indent=2))
