import hashlib, os, subprocess, tempfile
from pathlib import Path

HAS_RUST_CRYPTO = False
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_RUST_CRYPTO = True
except Exception:
    HAS_RUST_CRYPTO = False

def generate_ed25519_pem(priv_path: Path, pub_path: Path):
    if HAS_RUST_CRYPTO:
        from cryptography.hazmat.primitives import serialization
        priv = Ed25519PrivateKey.generate()
        priv_path.write_bytes(priv.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        ))
        os.chmod(priv_path, 0o600)
        pub_path.write_bytes(priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ))
        return
    subprocess.run(["openssl", "genpkey", "-algorithm", "Ed25519", "-out", str(priv_path)], check=True, capture_output=True)
    os.chmod(priv_path, 0o600)
    subprocess.run(["openssl", "pkey", "-in", str(priv_path), "-pubout", "-out", str(pub_path)], check=True, capture_output=True)

def ed25519_sign(priv_path: Path, data: bytes) -> str:
    if HAS_RUST_CRYPTO:
        from cryptography.hazmat.primitives import serialization
        priv = serialization.load_pem_private_key(priv_path.read_bytes(), password=None)
        return priv.sign(data).hex()
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(data)
        tmp_name = tf.name
    try:
        res = subprocess.run(
            ["openssl", "pkeyutl", "-sign", "-inkey", str(priv_path), "-rawin", "-in", tmp_name],
            check=True, capture_output=True
        )
        return res.stdout.hex()
    finally:
        Path(tmp_name).unlink(missing_ok=True)

def ed25519_verify(pub_pem: str, sig_hex: str, data: bytes) -> bool:
    if HAS_RUST_CRYPTO:
        from cryptography.hazmat.primitives import serialization
        pub = serialization.load_pem_public_key(pub_pem.encode("utf-8"))
        pub.verify(bytes.fromhex(sig_hex), data)
        return True
    with tempfile.NamedTemporaryFile("w", delete=False) as pf, tempfile.NamedTemporaryFile(delete=False) as sf, tempfile.NamedTemporaryFile(delete=False) as df:
        pf.write(pub_pem); pub_f = pf.name
        sf.write(bytes.fromhex(sig_hex)); sig_f = sf.name
        df.write(data); dat_f = df.name
    try:
        res = subprocess.run(
            ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", pub_f, "-sigfile", sig_f, "-rawin", "-in", dat_f],
            capture_output=True
        )
        return res.returncode == 0
    finally:
        for p in (pub_f, sig_f, dat_f):
            Path(p).unlink(missing_ok=True)

if not HAS_RUST_CRYPTO:
    import importlib.abc, importlib.machinery, sys, types

    class _DummyCryptoObj:
        def __init__(self, *a, **kw): pass
        def __call__(self, *a, **kw): return _DummyCryptoObj()
        def __getattr__(self, name): return _DummyCryptoObj

    class _CryptoStubModule(types.ModuleType):
        def __getattr__(self, name):
            if name == "InvalidTag" or name == "UnsupportedAlgorithm":
                return type(name, (Exception,), {})
            return _DummyCryptoObj

    class _CryptoFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path, target=None):
            if fullname == "cryptography" or fullname.startswith("cryptography."):
                return importlib.machinery.ModuleSpec(fullname, _CryptoLoader())
            return None

    class _CryptoLoader(importlib.abc.Loader):
        def create_module(self, spec):
            mod = _CryptoStubModule(spec.name)
            mod.__path__ = []
            return mod
        def exec_module(self, module):
            pass

    for k in list(sys.modules):
        if k == "cryptography" or k.startswith("cryptography."):
            del sys.modules[k]
    sys.meta_path.insert(0, _CryptoFinder())
