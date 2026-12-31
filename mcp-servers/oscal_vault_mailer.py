import gzip, hashlib, json, os, time
from pathlib import Path
from oscal_exporter import generate_oscal_package, OSCAL_OUT
from vault_backup_sync import ARCHIVE_DIR, RECEIPTS_FILE, encrypt_archive, push_github_vault, _get_gh_token, load_backup_env
from telemetry_spine import BASE, load_env, sync_email
from ed25519_signer import sign_payload

OSCAL_ARCHIVE_RECEIPT = BASE / "oscal_vault_delivery.json"

def archive_and_email_oscal(to_addr: str = "Salathaniebrown@gmail.com") -> dict:
    load_env()
    load_backup_env()
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    pkg = generate_oscal_package()
    summary = pkg["plan-of-action-and-milestones"]["summary"]
    ts = int(time.time())

    # 1. Gzip + AES-256-GCM encrypt the NIST OSCAL v1.1.2 bundle
    gz_path = ARCHIVE_DIR / f"oscal_ssp_poam_{ts}.jsonl.gz"
    with gzip.open(gz_path, "wb") as gz:
        gz.write((json.dumps(pkg, sort_keys=True) + "\n").encode("utf-8"))

    enc_meta = encrypt_archive(gz_path)
    target_repo = os.getenv("BACKUP_GH_REPO", "Salathaniebrown-prog/GIT-BASH-VAULT")
    token = _get_gh_token()

    vault_res = {"uploaded": False, "repo": target_repo}
    if token and target_repo:
        try:
            up = push_github_vault(enc_meta["enc_path"], target_repo, token)
            vault_res.update({"uploaded": True, "git_sha": up.get("git_sha", "")})
        except Exception as exc:
            vault_res["err"] = str(exc)[:100]

    receipts = json.loads(RECEIPTS_FILE.read_text(errors="ignore")) if RECEIPTS_FILE.exists() else {}
    receipts[gz_path.name] = {
        "archive": gz_path.name,
        "epoch": ts,
        "cipher_sha256": enc_meta["cipher_sha256"],
        "plain_sha256": enc_meta["plain_sha256"],
        "uploaded": vault_res["uploaded"],
    }
    RECEIPTS_FILE.write_text(json.dumps(receipts, indent=2) + "\n")

    # 2. Email Ed25519-signed compliance receipt to Salathaniebrown@gmail.com
    snap_p = BASE / "mesh_snapshot.json"
    manifest = json.loads(snap_p.read_text(errors="ignore")).get("manifest", {}) if snap_p.exists() else {}
    compliance_receipt = {
        "schema": "GIT-BASH-OSCAL-VAULT-RECEIPT-V1",
        "epoch": ts,
        "oscal_version": pkg["oscal-version"],
        "oscal_bundle_sha256": pkg["oscal_bundle_sha256"],
        "summary": summary,
        "aes256_gcm_vault": vault_res,
        "cipher_sha256": enc_meta["cipher_sha256"],
    }
    compliance_receipt.update(sign_payload(compliance_receipt))
    manifest["oscal_compliance_receipt"] = {k: v for k, v in compliance_receipt.items() if k != "public_key_pem"}

    email_res = sync_email(manifest, to_addr or os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))
    compliance_receipt["email_delivery"] = email_res
    OSCAL_ARCHIVE_RECEIPT.write_text(json.dumps(compliance_receipt, indent=2) + "\n")
    return compliance_receipt

if __name__ == "__main__":
    print(json.dumps(archive_and_email_oscal(), indent=2))
