import base64, os, subprocess, tempfile, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
VAULT_DIR = os.path.join(BASE_DIR, "vault")
SK_PEM = os.path.join(VAULT_DIR, "ed25519_8370_sk.pem")
PK_PEM = os.path.join(VAULT_DIR, "ed25519_8370_pk.pem")

def ensure_keys():
    os.makedirs(VAULT_DIR, exist_ok=True)
    if not os.path.exists(SK_PEM):
        subprocess.run(["openssl", "genpkey", "-algorithm", "Ed25519", "-out", SK_PEM], check=True)
        os.chmod(SK_PEM, 0o600)
    if not os.path.exists(PK_PEM):
        subprocess.run(["openssl", "pkey", "-in", SK_PEM, "-pubout", "-out", PK_PEM], check=True)
    return open(PK_PEM, "r", encoding="utf-8").read().strip()

def sign_merkle(merkle_root, count):
    pub_pem = ensure_keys()
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    payload = f"{merkle_root}:{count}:{ts}".encode("utf-8")
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        msg_path = tf.name
    sig_path = msg_path + ".sig"
    try:
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", SK_PEM, "-rawin", "-in", msg_path, "-out", sig_path], check=True)
        sig_hex = open(sig_path, "rb").read().hex()
    finally:
        for p in (msg_path, sig_path):
            if os.path.exists(p):
                os.remove(p)
    return {"algorithm": "Ed25519", "merkle_root": merkle_root, "count": count, "timestamp": ts, "signature_hex": sig_hex, "public_key_pem": pub_pem}

def verify_merkle(merkle_root, count, ts, signature_hex, public_key_pem=None):
    pub_pem = public_key_pem or ensure_keys()
    payload = f"{merkle_root}:{count}:{ts}".encode("utf-8")
    with tempfile.NamedTemporaryFile(delete=False) as tf_msg, tempfile.NamedTemporaryFile(delete=False) as tf_sig, tempfile.NamedTemporaryFile("w", delete=False) as tf_pk:
        tf_msg.write(payload)
        tf_sig.write(bytes.fromhex(signature_hex))
        tf_pk.write(pub_pem)
        msg_path, sig_path, pk_path = tf_msg.name, tf_sig.name, tf_pk.name
    try:
        res = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", pk_path, "-rawin", "-in", msg_path, "-sigfile", sig_path], capture_output=True)
        return res.returncode == 0
    except Exception:
        return False
    finally:
        for p in (msg_path, sig_path, pk_path):
            if os.path.exists(p):
                os.remove(p)
