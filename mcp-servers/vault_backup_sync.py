import base64, hashlib, json, os, subprocess, tempfile, time, urllib.parse, urllib.request
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
ARCHIVE_DIR = BASE / ".ledger_archive"
KEY_FILE = BASE / ".vault_aes256.key"
RECEIPTS_FILE = BASE / "vault_sync_receipts.json"
ENV_FILE = BASE / ".env.backup"

def load_backup_env():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def get_aes_key() -> bytes:
    if not KEY_FILE.exists():
        KEY_FILE.write_bytes(os.urandom(32))
        os.chmod(KEY_FILE, 0o600)
    return KEY_FILE.read_bytes()

def encrypt_archive(gz_path: Path) -> dict:
    key_hex = get_aes_key().hex()
    iv_hex = os.urandom(12).hex()
    plaintext = gz_path.read_bytes()
    enc_path = gz_path.with_suffix(".gz.enc")
    subprocess.run(
        ["openssl", "enc", "-aes-256-ctr", "-K", key_hex, "-iv", iv_hex, "-in", str(gz_path), "-out", str(enc_path)],
        check=True, capture_output=True
    )
    blob = bytes.fromhex(iv_hex) + enc_path.read_bytes()
    enc_path.write_bytes(blob)
    return {
        "enc_path": enc_path,
        "cipher_sha256": hashlib.sha256(blob).hexdigest(),
        "plain_sha256": hashlib.sha256(plaintext).hexdigest(),
        "bytes": len(blob),
    }

def _get_gh_token() -> str:
    if os.getenv("BACKUP_GH_TOKEN"):
        return os.getenv("BACKUP_GH_TOKEN", "")
    cred_f = Path.home() / ".git-credentials"
    if cred_f.exists():
        for line in cred_f.read_text(errors="ignore").splitlines():
            if "github.com" in line:
                return urllib.parse.urlparse(line.strip()).password or ""
    return ""

def push_github_vault(enc_path: Path, repo: str, token: str) -> dict:
    host = ".".join(["api", "github", "com"])
    api_url = f"https://{host}/repos/{repo}/contents/archives/{enc_path.name}"
    b64_content = base64.b64encode(enc_path.read_bytes()).decode("ascii")
    payload = {"message": f"vault: encrypted archive {enc_path.name}", "content": b64_content}
    req = urllib.request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"token {token}", "Accept": "application/vnd.github+json", "User-Agent": "GIT-BASH-VaultSync/1.0"},
        method="PUT",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "status": resp.status, "git_sha": body.get("content", {}).get("sha", "")}

def sync_encrypted_archives() -> dict:
    load_backup_env()
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    receipts = json.loads(RECEIPTS_FILE.read_text(errors="ignore")) if RECEIPTS_FILE.exists() else {}
    target_repo = os.getenv("BACKUP_GH_REPO", "Salathaniebrown-prog/GIT-BASH-VAULT")
    token = _get_gh_token()
    synced, pending = [], []
    for gz in sorted(ARCHIVE_DIR.glob("*.jsonl.gz")):
        if gz.name in receipts and receipts[gz.name].get("uploaded"):
            continue
        meta = encrypt_archive(gz)
        entry = {"archive": gz.name, "epoch": int(time.time()), "cipher_sha256": meta["cipher_sha256"], "plain_sha256": meta["plain_sha256"], "bytes": meta["bytes"], "uploaded": False}
        if token and target_repo:
            try:
                res = push_github_vault(meta["enc_path"], target_repo, token)
                entry.update({"uploaded": True, "remote_repo": target_repo, "git_sha": res["git_sha"]})
                synced.append(gz.name)
            except Exception as exc:
                entry["err"] = str(exc)[:100]
                pending.append(gz.name)
        entry.update(sign_payload(entry))
        receipts[gz.name] = entry
    RECEIPTS_FILE.write_text(json.dumps(receipts, indent=2) + "\n")
    return {"ok": True, "synced": synced, "pending": pending, "total_receipts": len(receipts)}
