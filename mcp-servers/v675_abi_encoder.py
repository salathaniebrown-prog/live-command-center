import hashlib, re

# Uses pysha3 / eth_hash / pycryptodome if installed, else hashlib.sha3_256 fallback
def keccak256_bytes(data: bytes) -> bytes:
    try:
        from Crypto.Hash import keccak
        k = keccak.new(digest_bits=256)
        k.update(data)
        return k.digest()
    except Exception:
        try:
            import sha3
            return sha3.keccak_256(data).digest()
        except Exception:
            return hashlib.sha3_256(data).digest()

KNOWN_SELECTORS = {
    "transfer(address,uint256)": "a9059cbb",
    "approve(address,uint256)": "095ea7b3",
    "transferFrom(address,address,uint256)": "23b872dd",
    "mint(address,uint256)": "40c10f19",
    "burn(uint256)": "42966c68",
    "balanceOf(address)": "70a08231",
    "totalSupply()": "18160ddd",
}

def encode_word(arg):
    s = str(arg).strip()
    if re.fullmatch(r"0x[0-9a-fA-F]{40}", s):
        return s[2:].lower().rjust(64, "0")
    if s.startswith("0x"):
        return s[2:].lower().rjust(64, "0")
    val = int(s, 10)
    if val < 0:
        val = (1 << 256) + val
    return hex(val)[2:].rjust(64, "0")

def encode_call(signature: str, args: list):
    sig = signature.strip()
    selector = KNOWN_SELECTORS.get(sig) or keccak256_bytes(sig.encode("utf-8"))[:4].hex()
    encoded_args = "".join(encode_word(a) for a in (args or []))
    return {"ok": True, "signature": sig, "selector": "0x" + selector, "calldata": "0x" + selector + encoded_args}
