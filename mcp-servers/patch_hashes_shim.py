from pathlib import Path

cc = Path.home() / "projects/GIT-BASH/mcp-servers/crypto_compat.py"
txt = cc.read_text()

if "primitives.hashes" not in txt:
    add_shim = """    sys.modules.setdefault("cryptography.hazmat.primitives.hashes", types.ModuleType("cryptography.hazmat.primitives.hashes"))
    class SHA256: name = "sha256"
    class SHA512: name = "sha512"
    sys.modules["cryptography.hazmat.primitives.hashes"].SHA256 = SHA256
    sys.modules["cryptography.hazmat.primitives.hashes"].SHA512 = SHA512
"""
    txt = txt.replace("    class Cipher:", add_shim + "    class Cipher:")
    cc.write_text(txt)
    print("HASHES_SHIM_ADDED")
