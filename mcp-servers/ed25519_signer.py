import hashlib, json
from pathlib import Path
from crypto_compat import generate_ed25519_pem, ed25519_sign, ed25519_verify, HAS_RUST_CRYPTO

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
PRIV_FILE = BASE / ".ed25519_private.pem"
PUB_FILE = BASE / "ed25519_public.pem"

def ensure_keys():
    if not PRIV_FILE.exists() or not PUB_FILE.exists():
        generate_ed25519_pem(PRIV_FILE, PUB_FILE)
    return PRIV_FILE, PUB_FILE.read_text(encoding="utf-8")

def sign_payload(obj: dict) -> dict:
    priv_p, pub_pem = ensure_keys()
    clean = {k: v for k, v in obj.items() if k not in {"ed25519_sig", "ed25519_pub_fingerprint", "public_key_pem"}}
    canonical = json.dumps(clean, sort_keys=True).encode("utf-8")
    sig_hex = ed25519_sign(priv_p, canonical)
    fp = hashlib.sha256(pub_pem.encode("utf-8")).hexdigest()[:16]
    return {"ed25519_sig": sig_hex, "ed25519_pub_fingerprint": fp, "public_key_pem": pub_pem}

def verify_payload(obj: dict) -> dict:
    _, default_pub_pem = ensure_keys()
    sig_hex = obj.get("ed25519_sig", "")
    pub_pem = obj.get("public_key_pem", default_pub_pem)
    if not sig_hex:
        return {"verified": False, "err": "MISSING_SIG"}
    clean = {k: v for k, v in obj.items() if k not in {"ed25519_sig", "ed25519_pub_fingerprint", "public_key_pem"}}
    canonical = json.dumps(clean, sort_keys=True).encode("utf-8")
    try:
        ok = ed25519_verify(pub_pem, sig_hex, canonical)
        return {
            "verified": ok,
            "algorithm": "Ed25519",
            "backend": "rust-cryptography" if HAS_RUST_CRYPTO else "openssl-cli",
            "fingerprint": hashlib.sha256(pub_pem.encode("utf-8")).hexdigest()[:16],
            "payload_sha256": hashlib.sha256(canonical).hexdigest(),
        }
    except Exception as exc:
        return {"verified": False, "err": str(exc)}
