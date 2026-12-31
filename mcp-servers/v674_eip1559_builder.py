import json, re, urllib.request

RPC_URL = "https://base.org"
CHAIN_ID_INT = 84532
CHAIN_ID_HEX = "0x14a34"

def _rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
    req = urllib.request.Request(RPC_URL, data=body, headers={"Content-Type": "application/json", "User-Agent": "ASTRA-v674"})
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return json.loads(resp.read().decode("utf-8")).get("result")

def build_unsigned_eip1559(from_addr, to_addr, amount_eth, data_hex="0x"):
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", from_addr or ""):
        return False, {"error": "invalid_from_address"}
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", to_addr or ""):
        return False, {"error": "invalid_to_address"}
    try:
        wei_val = int(round(float(amount_eth) * 10**18))
        if wei_val < 0:
            raise ValueError("negative")
    except Exception:
        return False, {"error": "invalid_amount_eth"}

    nonce_hex = "0x0"
    base_fee_wei = 1_000_000_000  # 1 gwei fallback
    try:
        n_res = _rpc("eth_getTransactionCount", [from_addr, "pending"])
        if n_res:
            nonce_hex = n_res
        g_res = _rpc("eth_gasPrice", [])
        if g_res:
            base_fee_wei = max(100_000_000, int(g_res, 16))
    except Exception:
        pass

    priority_wei = 100_000_000  # 0.1 gwei tip
    max_fee_wei = base_fee_wei * 2 + priority_wei
    gas_limit = 21000 if (not data_hex or data_hex == "0x") else 120000

    tx = {
        "type": "0x2",
        "chainId": CHAIN_ID_HEX,
        "from": from_addr,
        "to": to_addr,
        "nonce": nonce_hex,
        "value": hex(wei_val),
        "gas": hex(gas_limit),
        "maxPriorityFeePerGas": hex(priority_wei),
        "maxFeePerGas": hex(max_fee_wei),
        "data": data_hex if str(data_hex).startswith("0x") else "0x"
    }
    return True, {"ok": True, "chain": "BASE_SEPOLIA", "chain_id": CHAIN_ID_INT, "unsigned_tx": tx}
