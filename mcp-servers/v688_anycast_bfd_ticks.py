import hashlib, math, random, time

ANYCAST_VIP = "10.250.255.100/32"
BFD_STATE = {
    "vip": ANYCAST_VIP,
    "active_dc": "DC-ALPHA-GREENSBORO",
    "standby_dc": "DC-BETA-PIEDMONT",
    "bfd_detect_ms": 50,
    "link_health": {"SPINE-01": "UP", "SPINE-02": "UP", "SPINE-03": "UP", "SPINE-04": "UP"},
    "failover_count": 0,
    "last_failover_ms": 0.0,
}

def trigger_bfd_failover(failed_spine="SPINE-01"):
    sp = str(failed_spine or "SPINE-01").upper()
    if sp in BFD_STATE["link_health"]:
        BFD_STATE["link_health"][sp] = "DOWN_REROUTED" if BFD_STATE["link_health"][sp] == "UP" else "UP"
    down_cnt = sum(1 for v in BFD_STATE["link_health"].values() if v != "UP")
    BFD_STATE["active_dc"] = "DC-BETA-PIEDMONT" if down_cnt >= 2 else "DC-ALPHA-GREENSBORO"
    BFD_STATE["failover_count"] += 1
    BFD_STATE["last_failover_ms"] = round(38.0 + (down_cnt * 4.5), 1)
    return {"ok": True, "version": "v688", **BFD_STATE}

def get_edge_tick_stream():
    t = time.time()
    btc_px = round(98450.0 + 320.0 * math.sin(t * 0.35), 2)
    eth_px = round(3480.0 + 28.0 * math.cos(t * 0.42), 2)
    astra_px = round(1.84 + 0.09 * math.sin(t * 0.6), 4)
    mempool_tps = int(4200 + 850 * abs(math.sin(t * 0.5)))
    return {
        "ok": True,
        "version": "v688",
        "edge_tier": "STATELESS_CONTAINER_WS_FANOUT",
        "anycast": BFD_STATE,
        "ticks": {"BTC_USD": btc_px, "ETH_USD": eth_px, "ASTRA_USD": astra_px},
        "mempool_tps": mempool_tps,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
