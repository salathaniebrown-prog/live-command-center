import asyncio, json, os, time, urllib.request
from collections import deque

TICK_BUFFER = deque(maxlen=250)
OTEL_SPANS = deque(maxlen=250)
DUNE_CACHE = {}
_WS_RUNNING = False

def emit_otel_span(name, attrs=None, duration_ms=0.0):
    span = {
        "trace_id": os.urandom(8).hex(),
        "span_id": os.urandom(4).hex(),
        "name": name,
        "ts": round(time.time(), 3),
        "duration_ms": round(duration_ms, 2),
        "attributes": attrs or {}
    }
    OTEL_SPANS.append(span)
    return span

async def _coinbase_ws_loop():
    global _WS_RUNNING
    try:
        import websockets
    except ImportError:
        _WS_RUNNING = False
        return
    uri = "wss://https://coinbase.com"
    sub = {"type": "subscribe", "product_ids": ["BTC-USD", "ETH-USD", "SOL-USD"], "channels": ["ticker"]}
    while _WS_RUNNING:
        try:
            async with websockets.connect(uri, ping_interval=20) as ws:
                await ws.send(json.dumps(sub))
                emit_otel_span("ws.coinbase.connected", {"products": "BTC,ETH,SOL"})
                while _WS_RUNNING:
                    raw = await asyncio.wait_for(ws.recv(), timeout=15)
                    msg = json.loads(raw)
                    if msg.get("type") == "ticker" and "price" in msg:
                        tick = {
                            "pair": msg["product_id"],
                            "price": float(msg["price"]),
                            "vol_24h": float(msg.get("volume_24h", 0)),
                            "ts": round(time.time(), 2)
                        }
                        TICK_BUFFER.append(tick)
        except Exception as e:
            emit_otel_span("ws.coinbase.reconnect", {"err": str(e)[:60]})
            await asyncio.sleep(3)

def start_ws_feed():
    global _WS_RUNNING
    if not _WS_RUNNING:
        _WS_RUNNING = True
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(_coinbase_ws_loop())
        except RuntimeError:
            pass
    return {"ok": True, "ws_running": _WS_RUNNING, "buffered_ticks": len(TICK_BUFFER)}

def run_dunesql_query(query_id=3237025, sql_override=None):
    t0 = time.time()
    api_key = os.environ.get("DUNE_API_KEY", "")
    if api_key:
        url = f"https://dune.com{query_id}/results?limit=10"
        req = urllib.request.Request(url, headers={"X-Dune-API-Key": api_key})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode())
                rows = data.get("result", {}).get("rows", [])
                DUNE_CACHE[str(query_id)] = rows
                ms = (time.time() - t0) * 1000
                span = emit_otel_span("dunesql.exec", {"query_id": query_id, "mode": "live", "rows": len(rows)}, ms)
                return {"ok": True, "mode": "live", "query_id": query_id, "rows": rows, "span": span}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    # Local telemetry fallback when DUNE_API_KEY is unset
    latest = {}
    for t in TICK_BUFFER:
        latest[t["pair"]] = t["price"]
    rows = [{"pair": k, "spot_usd": v, "source": "local_ws_ring"} for k, v in latest.items()]
    DUNE_CACHE[str(query_id)] = rows
    ms = (time.time() - t0) * 1000
    span = emit_otel_span("dunesql.exec", {"query_id": query_id, "mode": "local_ring", "rows": len(rows)}, ms)
    return {"ok": True, "mode": "local_ring", "query_id": query_id, "rows": rows, "span": span}

def export_otel_traces(limit=25):
    spans = list(OTEL_SPANS)[-limit:]
    otlp_endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    exported = False
    if otlp_endpoint and spans:
        try:
            req = urllib.request.Request(
                otlp_endpoint.rstrip("/") + "/v1/traces",
                data=json.dumps({"resourceSpans": spans}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=5):
                exported = True
        except Exception:
            exported = False
    return {"ok": True, "otlp_pushed": exported, "count": len(spans), "spans": spans}

def handle_bridge_rpc(method, params):
    if method == "ws.start":
        return start_ws_feed()
    if method == "ws.ticks":
        limit = int((params or {}).get("limit", 15))
        return {"ok": True, "ws_running": _WS_RUNNING, "ticks": list(TICK_BUFFER)[-limit:]}
    if method == "dunesql.run":
        qid = int((params or {}).get("query_id", 3237025))
        return run_dunesql_query(qid, (params or {}).get("sql"))
    if method == "otel.export":
        return export_otel_traces(int((params or {}).get("limit", 25)))
    return None
