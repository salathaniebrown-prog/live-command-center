import os, hmac, json, hashlib

KEY_PATH = os.path.expanduser("~/live-command-center/state/mesh_hmac.key")

def load_key() -> bytes:
    with open(KEY_PATH, "r") as f:
        return f.read().strip().encode("utf-8")

def sign_payload(payload_dict: dict) -> dict:
    clean = {k: v for k, v in payload_dict.items() if k != "hmac_sig"}
    canonical = json.dumps(clean, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(load_key(), canonical, hashlib.sha256).hexdigest()
    clean["hmac_sig"] = sig
    return clean

def verify_packet(raw_str: str) -> tuple[bool, dict]:
    try:
        data = json.loads(raw_str)
        recv_sig = data.get("hmac_sig", "")
        if not recv_sig:
            return False, {}
        clean = {k: v for k, v in data.items() if k != "hmac_sig"}
        canonical = json.dumps(clean, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected = hmac.new(load_key(), canonical, hashlib.sha256).hexdigest()
        return hmac.compare_digest(recv_sig, expected), data
    except Exception:
        return False, {}
