import time

TOTAL_SUPPLY = 1_000_000_000  # 1B ASTRA Utility & Compute Token

ALLOCATIONS = [
    {"tranche": "Founders & Core Engineering", "pct": 15.0, "tokens": 150_000_000, "cliff_months": 12, "vesting_months": 36, "tge_unlock_pct": 0.0},
    {"tranche": "Strategic Investors", "pct": 20.0, "tokens": 200_000_000, "cliff_months": 6, "vesting_months": 24, "tge_unlock_pct": 5.0},
    {"tranche": "Compute & Node Staking Incentives", "pct": 40.0, "tokens": 400_000_000, "cliff_months": 0, "vesting_months": 48, "tge_unlock_pct": 5.0},
    {"tranche": "DAO Treasury & Hardware Expansion", "pct": 15.0, "tokens": 150_000_000, "cliff_months": 3, "vesting_months": 36, "tge_unlock_pct": 10.0},
    {"tranche": "Cross-Chain Liquidity & Bridge Pool", "pct": 10.0, "tokens": 100_000_000, "cliff_months": 0, "vesting_months": 12, "tge_unlock_pct": 50.0},
]

HARDWARE_PROVISIONING_PARITY = {
    "dc_alpha_greensboro": {"racks": 32, "h100_gpus": 512, "storage_pb": 24.0, "dwdm_tbps": 1.6, "gens": 10},
    "dc_beta_piedmont": {"racks": 32, "h100_gpus": 512, "storage_pb": 24.0, "dwdm_tbps": 1.6, "gens": 10},
    "token_utility_hooks": [
        "GAS_AND_DWDM_SETTLEMENT: 50% fee burn sink, 35% H100 validator staking yield, 15% DAO hardware reserve",
        "NODE_COLLATERAL_STAKING: Minimum 25,000 ASTRA staked per virtual/physical rack slot for slashing protection",
        "GOVERNANCE_WEIGHTING: veASTRA lockup multiplier (1x at 3m up to 4x at 48m) for rack & chain upgrades",
    ],
}

def simulate_tokenomics(scenario="BASELINE", months=48):
    sc = str(scenario or "BASELINE").upper()
    fee_mult = {"BASELINE": 1.0, "BEAR_70PCT_DRAWDOWN": 0.35, "MIGRATION_SURGE_5X": 3.4}.get(sc, 1.0)
    burn_rate_pct = 50.0
    timeline = []
    cum_burned = 0.0

    for m in range(0, min(60, max(12, int(months))) + 1, 6):
        unlocked = 0.0
        for a in ALLOCATIONS:
            tge = a["tokens"] * (a["tge_unlock_pct"] / 100.0)
            rem = a["tokens"] - tge
            if m <= a["cliff_months"]:
                vested = 0.0
            else:
                active_m = min(a["vesting_months"], m - a["cliff_months"])
                vested = rem * (active_m / max(1, a["vesting_months"]))
            unlocked += tge + vested

        # Monthly compute + cross-chain fee burn sink (64 racks * 1,024 H100 baseline demand)
        monthly_fee_volume = 1_850_000 * fee_mult * (1.0 + 0.015 * m)
        if m > 0:
            cum_burned += monthly_fee_volume * (burn_rate_pct / 100.0) * 6
        net_circulating = max(0.0, round(unlocked - cum_burned, 2))
        staking_apr = round(min(28.0, 6.5 + (fee_mult * 4.2)), 2)
        timeline.append({
            "month": m,
            "gross_unlocked": round(unlocked, 2),
            "cumulative_burned": round(cum_burned, 2),
            "net_circulating": net_circulating,
            "est_staking_apr_pct": staking_apr,
        })

    return {
        "ok": True,
        "version": "v684",
        "scenario": sc,
        "total_genesis_supply": TOTAL_SUPPLY,
        "burn_sink_pct": burn_rate_pct,
        "allocations": ALLOCATIONS,
        "hardware_provisioning": HARDWARE_PROVISIONING_PARITY,
        "projection": timeline,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
