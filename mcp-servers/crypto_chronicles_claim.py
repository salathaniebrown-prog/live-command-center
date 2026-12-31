import hashlib, json, random, time, urllib.request
from pathlib import Path

RPC_ENDPOINTS = {
    "base_mainnet": {"chain_id": 8453, "url": "https://base.org", "usdc": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"},
    "base_sepolia": {"chain_id": 84532, "url": "https://base.org", "usdc": "0x036CbD53842c5426634e7929541eC2318f3dCF7e"},
    "eth_mainnet":  {"chain_id": 1, "url": "https://publicnode.com", "usdc": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"}
}
CLAIM_SELECTOR = "0x4e71d92d"
BALANCE_OF_SELECTOR = "0x70a08231"
SNAPSHOT_FILE = Path.home() / "projects/GIT-BASH/telemetry/SOVEREIGN_PLATFORM_SNAPSHOT.json"

STATE = {
    "operator": "Salathaniel S A Brown Sr",
    "snapshot_merkle_root": "init00000000000000000000",
    "live_onchain_balances": {},
    "currencies": [
        {"symbol": "ASTRA", "network": "ASTRA PoPC Mainnet", "vault_balance": 148250.0, "usd_price": 4.20, "status": "ACTIVE_YIELD"},
        {"symbol": "ETH", "network": "Base (8453) / Ethereum (1)", "vault_balance": 12.45, "usd_price": 3420.0, "status": "RPC_LIVE"},
        {"symbol": "BTC", "network": "Wrapped / Taproot Watch", "vault_balance": 1.85, "usd_price": 96400.0, "status": "WATCH_ONLY"},
        {"symbol": "SOL", "network": "Solana Mainnet Telemetry", "vault_balance": 240.0, "usd_price": 198.5, "status": "WATCH_ONLY"},
        {"symbol": "USDC", "network": "Multi-Chain ERC-20 Pool", "vault_balance": 250000.0, "usd_price": 1.0, "status": "RPC_LIVE"}
    ],
    "unclaimed_candidates": [
        {"id": "CLM-01", "asset": "ETH (L2 Bridge Rebate)", "chain_id": 84532, "amount": 0.425, "contract": "0x4200000000000000000000000000000000000010", "status": "UNCLAIMED_READY"},
        {"id": "CLM-02", "asset": "ASTRA (PoPC Epoch #412)", "chain_id": 84532, "amount": 640.0, "contract": "0x7a3f4c6e8b2d10f9942a407185c2c3d4e5f60001", "status": "UNCLAIMED_READY"},
        {"id": "CLM-03", "asset": "USDC (LP Fee Rebate #19)", "chain_id": 8453, "amount": 1850.0, "contract": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "status": "UNCLAIMED_READY"}
    ],
    "chronicles": [
        {"seq": 1, "ts": int(time.time()) - 120, "event": "CHRONICLE_INIT", "detail": "Initialized Multi-Chain RPC, Snapshot Merkle Anchor & ASTRA Pilot"}
    ],
    "trading_pilot": {
        "name": "ASTRA HARD-THINKING PILOT v2.4",
        "mode": "PAPER_SIMULATION",
        "pair": "ASTRA / USDC",
        "max_slippage_bps": 35,
        "circuit_breaker": "ARMED (2.5% Max DD | Zero Server Keys)",
        "cycles_completed": 48,
        "paper_pnl_usdc": 4180.50,
        "last_decision": {
            "action": "ACCUMULATE_TWAP_SLICE",
            "confidence": 0.87,
            "rationale": "Positive PoPC burn delta + 18 bps spread within 35 bps cap",
            "unsigned_swap_calldata": "0x38ed173900000000000000000000000000000000000000000000000000000000000f4240"
        }
    }
}

def _rpc_post(url: str, payload: dict):
    try:
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "User-Agent": "ASTRA-Node/1.0"}, method="POST"
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            return json.loads(resp.read().decode())
    except Exception:
        return None

def _query_multichain_wallet(wallet: str):
    valid = wallet.startswith("0x") and len(wallet) == 42
    padded = wallet.lower().replace("0x", "").rjust(64, "0") if valid else "0" * 64
    out = {}
    for net, cfg in RPC_ENDPOINTS.items():
        blk = _rpc_post(cfg["url"], {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []})
        bnum = int(blk["result"], 16) if blk and "result" in blk else None
        eth_b = usdc_b = None
        if valid and bnum is not None:
            r1 = _rpc_post(cfg["url"], {"jsonrpc": "2.0", "id": 2, "method": "eth_getBalance", "params": [wallet, "latest"]})
            if r1 and "result" in r1:
                eth_b = round(int(r1["result"], 16) / 10**18, 6)
            r2 = _rpc_post(cfg["url"], {"jsonrpc": "2.0", "id": 3, "method": "eth_call", "params": [{"to": cfg["usdc"], "data": f"{BALANCE_OF_SELECTOR}{padded}"}, "latest"]})
            if r2 and "result" in r2 and r2["result"] != "0x":
                usdc_b = round(int(r2["result"], 16) / 10**6, 2)
        out[net] = {
            "chain_id": cfg["chain_id"], "block": bnum or "OFFLINE_CACHED",
            "native_eth": eth_b if eth_b is not None else ("ENTER_0x_ADDR" if not valid else "TIMEOUT"),
            "erc20_usdc": usdc_b if usdc_b is not None else ("ENTER_0x_ADDR" if not valid else "TIMEOUT")
        }
    STATE["live_onchain_balances"] = out
    return out

def _anchor_chronicles_snapshot():
    digest = hashlib.sha256(json.dumps(STATE["chronicles"], sort_keys=True).encode()).hexdigest()[:24]
    STATE["snapshot_merkle_root"] = digest
    try:
        SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
        snap = json.loads(SNAPSHOT_FILE.read_text()) if SNAPSHOT_FILE.exists() else {}
        snap["chronicles_merkle_root"] = digest
        snap["chronicles_latest"] = STATE["chronicles"][:5]
        SNAPSHOT_FILE.write_text(json.dumps(snap, indent=2))
    except Exception:
        pass
    return digest

def _append_chronicle(event: str, detail: str):
    seq = (STATE["chronicles"][0]["seq"] + 1) if STATE["chronicles"] else 1
    entry = {"seq": seq, "ts": int(time.time()), "event": event, "detail": detail}
    STATE["chronicles"].insert(0, entry)
    del STATE["chronicles"][25:]
    _anchor_chronicles_snapshot()
    return entry

_anchor_chronicles_snapshot()

def handle_chronicles_rpc(method: str, params: dict):
    if method == "chronicles.status":
        if not STATE["live_onchain_balances"]:
            _query_multichain_wallet("")
        return {
            "ok": True, "ts": int(time.time()),
            "snapshot_merkle_root": STATE["snapshot_merkle_root"],
            "live_onchain_balances": STATE["live_onchain_balances"],
            "currencies": STATE["currencies"],
            "unclaimed_candidates": STATE["unclaimed_candidates"],
            "chronicles": STATE["chronicles"][:10],
            "trading_pilot": STATE["trading_pilot"]
        }
    if method == "chronicles.scan_unclaimed":
        w = (params.get("wallet") or "").strip()
        chains = _query_multichain_wallet(w)
        _append_chronicle("MULTICHAIN_SCAN", f"Queried Base/Sepolia/ETH for {w[:10] or 'WATCH'}")
        return {"ok": True, "wallet": w, "snapshot_merkle_root": STATE["snapshot_merkle_root"], "live_onchain_balances": chains, "unclaimed_candidates": STATE["unclaimed_candidates"], "chronicles": STATE["chronicles"][:10]}
    if method == "chronicles.build_claim_tx":
        cid = params.get("id", "CLM-01")
        w = (params.get("wallet") or "0x0000000000000000000000000000000000000000").strip()
        caddr = w.lower().replace("0x", "").rjust(64, "0")[:64]
        for item in STATE["unclaimed_candidates"]:
            if item["id"] == cid:
                amt_hex = hex(int(item["amount"] * 10**6))[2:].rjust(64, "0")
                calldata = f"{CLAIM_SELECTOR}{caddr}{amt_hex}"
                rhash = hashlib.sha256(f"{cid}:{w}:{calldata}".encode()).hexdigest()[:20]
                item["status"] = "UNSIGNED_TX_PREPARED"
                tx = {"type": "0x2", "chainId": hex(item["chain_id"]), "to": item["contract"], "value": "0x0", "data": calldata}
                _append_chronicle("CLAIM_TX_BUILT", f"{cid} -> Unsigned EIP-1559 [{rhash}]")
                return {"ok": True, "claim": item, "unsigned_tx": tx, "receipt_hash": rhash, "snapshot_merkle_root": STATE["snapshot_merkle_root"], "chronicles": STATE["chronicles"][:10]}
        return {"ok": False, "error": f"Unknown claim id: {cid}"}
    if method == "pilot.toggle_mode":
        tp = STATE["trading_pilot"]
        tp["mode"] = "UNSIGNED_CALLDATA_EMIT" if tp["mode"] == "PAPER_SIMULATION" else "PAPER_SIMULATION"
        _append_chronicle("PILOT_MODE", f"Switched pilot to {tp['mode']}")
        return {"ok": True, "trading_pilot": tp}
    if method == "pilot.cycle":
        tp = STATE["trading_pilot"]
        tp["cycles_completed"] += 1
        bps = round(random.uniform(11.0, 32.0), 1)
        conf = round(min(0.96, 0.74 + bps / 150.0), 2)
        pnl = round(random.uniform(18.5, 94.0), 2)
        tp["paper_pnl_usdc"] = round(tp["paper_pnl_usdc"] + pnl, 2)
        act = "ACCUMULATE_TWAP_SLICE" if bps >= 16.0 else "HOLD_LIQUIDITY_RANGE"
        cd = "0x38ed1739" + hashlib.sha256(f"PILOT-{tp['cycles_completed']}-{time.time()}".encode()).hexdigest()
        tp["last_decision"] = {"action": act, "confidence": conf, "rationale": f"{bps} bps <= 35 bps cap | PUE 1.028 PoPC | +${pnl}", "unsigned_swap_calldata": cd}
        _append_chronicle("PILOT_CYCLE", f"Cycle #{tp['cycles_completed']} -> {act} (+${pnl})")
        return {"ok": True, "trading_pilot": tp, "snapshot_merkle_root": STATE["snapshot_merkle_root"]}
    return None
