import math, time

POOL = {
    "pair": "ASTRA/USDC",
    "reserve_astra": 2_500_000.0,
    "reserve_usdc": 4_600_000.0,
    "fee_bps": 30,  # 0.30% swap fee (50% routed to PoPC burn sink)
    "total_swaps": 0,
    "cumulative_fee_usdc": 0.0,
}

def get_pool_state():
    spot = round(POOL["reserve_usdc"] / POOL["reserve_astra"], 6)
    k = round(POOL["reserve_astra"] * POOL["reserve_usdc"], 2)
    bids = [[round(spot * (1 - 0.004 * i), 4), round(45000 * i, 1)] for i in range(1, 6)]
    asks = [[round(spot * (1 + 0.004 * i), 4), round(42000 * i, 1)] for i in range(1, 6)]
    return {"ok": True, "version": "v693", "spot_price_usdc": spot, "invariant_k": k, "pool": POOL, "orderbook": {"bids": bids, "asks": asks}}

def execute_amm_swap(side, amount_in):
    amt = float(amount_in or 0)
    if amt <= 0:
        return False, {"error": "invalid_amount_in"}
    fee_mult = 1.0 - (POOL["fee_bps"] / 10000.0)
    net_in = amt * fee_mult
    if str(side).upper() == "BUY_ASTRA":
        # Input USDC -> Output ASTRA
        new_usdc = POOL["reserve_usdc"] + net_in
        new_astra = (POOL["reserve_astra"] * POOL["reserve_usdc"]) / new_usdc
        out_amt = round(POOL["reserve_astra"] - new_astra, 4)
        POOL["reserve_usdc"] = round(POOL["reserve_usdc"] + amt, 4)
        POOL["reserve_astra"] = round(new_astra, 4)
        POOL["cumulative_fee_usdc"] = round(POOL["cumulative_fee_usdc"] + (amt - net_in), 4)
    else:
        # Input ASTRA -> Output USDC
        new_astra = POOL["reserve_astra"] + net_in
        new_usdc = (POOL["reserve_astra"] * POOL["reserve_usdc"]) / new_astra
        out_amt = round(POOL["reserve_usdc"] - new_usdc, 4)
        POOL["reserve_astra"] = round(POOL["reserve_astra"] + amt, 4)
        POOL["reserve_usdc"] = round(new_usdc, 4)
        spot = POOL["reserve_usdc"] / POOL["reserve_astra"]
        POOL["cumulative_fee_usdc"] = round(POOL["cumulative_fee_usdc"] + (amt - net_in) * spot, 4)
    POOL["total_swaps"] += 1
    return True, {"ok": True, "side": str(side).upper(), "amount_in": amt, "amount_out": out_amt, **get_pool_state()}
