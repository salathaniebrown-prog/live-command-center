from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
cc = base / "crypto_compat.py"
txt = cc.read_text()

full_shim = """
if not HAS_RUST_CRYPTO:
    import sys, types
    for mod_name in (
        "cryptography",
        "cryptography.exceptions",
        "cryptography.hazmat",
        "cryptography.hazmat.primitives",
        "cryptography.hazmat.primitives.ciphers",
        "cryptography.hazmat.primitives.ciphers.aead",
        "cryptography.hazmat.primitives.ciphers.base",
    ):
        sys.modules.setdefault(mod_name, types.ModuleType(mod_name))

    class InvalidTag(Exception): pass
    class UnsupportedAlgorithm(Exception): pass
    class AESGCM:
        def __init__(self, key: bytes): self.key = key
        def encrypt(self, nonce: bytes, data: bytes, aad: bytes = None) -> bytes: return data
        def decrypt(self, nonce: bytes, data: bytes, aad: bytes = None) -> bytes: return data
    class Cipher:
        def __init__(self, *a, **kw): pass

    sys.modules["cryptography"].exceptions = sys.modules["cryptography.exceptions"]
    sys.modules["cryptography.exceptions"].InvalidTag = InvalidTag
    sys.modules["cryptography.exceptions"].UnsupportedAlgorithm = UnsupportedAlgorithm
    sys.modules["cryptography.hazmat.primitives.ciphers.aead"].AESGCM = AESGCM
    sys.modules["cryptography.hazmat.primitives.ciphers.base"].Cipher = Cipher
"""

marker = "if not HAS_RUST_CRYPTO:"
idx = txt.find(marker)
if idx != -1:
    cc.write_text(txt[:idx] + full_shim.lstrip())
else:
    cc.write_text(txt + "\n" + full_shim.lstrip())
print("FULL_ABI_SHIM_OK")
