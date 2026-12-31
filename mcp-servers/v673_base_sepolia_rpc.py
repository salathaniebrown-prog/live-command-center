import json, re, time, urllib.request

RPC_URL = "https://base.org"
CHAIN_ID = 84532

def _rpc(method, params):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
    req = urllib.request.Request(RPC_URL, data=payload, headers={"Content-Type": "application/json", "User-Agent": "ASTRA-v673"})
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return json.loads(resp.read().decode("utf-8")).get("result")

def fetch_chain_status(watch_addr=None):
    t0 = time.time()
    try:
        blk_hex = _rpc("eth_blockNumber", [])
        block_num = int(blk_hex, 16) if blk_hex else 0
        bal_eth = None
        if watch_addr and re.fullmatch(r"0x[0-9a-fA-F]{40}", watch_addr):
            wei_hex = _rpc("eth_getBalance", [watch_addr, "latest"])
            if wei_hex:
                bal_eth = round(int(wei_hex, 16) / 1e18, 8)
        return {
            "ok": True,
            "chain": "BASE_SEPOLIA",
            "chain_id": CHAIN_ID,
            "rpc": RPC_URL,
            "block_number": block_num,
            "watch_address": watch_addr or None,
            "balance_eth": bal_eth,
            "rtt_ms": round((time.time() - t0) * 1000, 1),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }
    except Exception as exc:
        return {
            "ok": False,
            "chain": "BASE_SEPOLIA",
            "chain_id": CHAIN_ID,
            "block_number": None,
            "error": str(exc)[:80]
        }
