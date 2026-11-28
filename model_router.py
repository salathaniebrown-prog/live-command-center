import os
import asyncio
from aiohttp import web, ClientSession, ClientTimeout

FAST_LOCAL_UPSTREAM = "http://127.0.0.1:11434/api/generate"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
HEAVY_CLOUD_UPSTREAM = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent?key={GEMINI_API_KEY}"

async def forward_request(target_url: str, payload: dict, timeout_sec: int = 8):
    timeout = ClientTimeout(total=timeout_sec)
    async with ClientSession(timeout=timeout) as session:
        async with session.post(target_url, json=payload) as resp:
            return resp.status, await resp.json()

async def route_fast_8108(request: web.Request) -> web.Response:
    payload = await request.json()
    try:
        status, data = await forward_request(FAST_LOCAL_UPSTREAM, payload, timeout_sec=4)
        return web.json_response({"routed_via": "8108-local", "data": data}, status=status)
    except Exception as e:
        status, data = await forward_request("http://127.0.0.1:8109/infer", payload, timeout_sec=15)
        return web.json_response({"routed_via": "8108->8109-failover", "reason": str(e), "data": data}, status=status)

async def route_heavy_8109(request: web.Request) -> web.Response:
    payload = await request.json()
    status, data = await forward_request(HEAVY_CLOUD_UPSTREAM, payload, timeout_sec=20)
    return web.json_response({"routed_via": "8109-heavy", "data": data}, status=status)

async def start_routers():
    app_8108 = web.Application()
    app_8108.router.add_post("/infer", route_fast_8108)

    app_8109 = web.Application()
    app_8109.router.add_post("/infer", route_heavy_8109)

    runner_8108 = web.AppRunner(app_8108)
    runner_8109 = web.AppRunner(app_8109)
    await runner_8108.setup()
    await runner_8109.setup()

    await web.TCPSite(runner_8108, "127.0.0.1", 8108).start()
    await web.TCPSite(runner_8109, "127.0.0.1", 8109).start()
    print("Studio Pro Routers online: 8108 (Fast/Failover) & 8109 (Heavy)")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(start_routers())
import json as _pool_json
import os as _pool_os
import threading as _pool_threading
import time as _pool_time
import uuid as _pool_uuid
from datetime import datetime as _pool_dt, timezone as _pool_tz

_POOL_LOCK = _pool_threading.Lock()
_POOL_STATE_FILE = _pool_os.path.expanduser(
    "~/alstra-langgraph/alstra-sovereign-core/ledger/router_pool_state.json"
)


def _pool_now_iso() -> str:
    return _pool_dt.now(_pool_tz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pool_default_state() -> dict:
    return {
        "updated_utc": _pool_now_iso(),
        "nodes": {
            "local-gateway-8099": {
                "id": "local-gateway-8099",
                "endpoint": "http://127.0.0.1:8099",
                "model": "alstra-core",
                "status": "active",
                "weight": 100,
                "max_concurrency": 8,
                "active_requests": 0,
                "credits_remaining": 100000.0,
                "success_count": 0,
                "error_count": 0,
                "consecutive_errors": 0,
                "avg_latency_ms": 0.0,
                "cooldown_until": 0.0,
                "last_seen_utc": _pool_now_iso(),
            }
        },
        "leases": {},
    }


def _pool_load() -> dict:
    _pool_os.makedirs(_pool_os.path.dirname(_POOL_STATE_FILE), exist_ok=True)
    if not _pool_os.path.isfile(_POOL_STATE_FILE):
        state = _pool_default_state()
        _pool_save(state)
        return state
    try:
        with open(_POOL_STATE_FILE, "r", encoding="utf-8") as f:
            data = _pool_json.load(f)
        if isinstance(data, dict) and isinstance(data.get("nodes"), dict):
            data.setdefault("leases", {})
            return data
    except Exception:
        pass
    return _pool_default_state()


def _pool_save(state: dict) -> None:
    _pool_os.makedirs(_pool_os.path.dirname(_POOL_STATE_FILE), exist_ok=True)
    state["updated_utc"] = _pool_now_iso()
    tmp_path = _POOL_STATE_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        _pool_json.dump(state, f, indent=2)
    _pool_os.replace(tmp_path, _POOL_STATE_FILE)


def _pool_refresh_cooldowns(state: dict) -> None:
    now_ts = _pool_time.time()
    for node in state.get("nodes", {}).values():
        if node.get("status") == "cooldown" and now_ts >= float(node.get("cooldown_until", 0.0)):
            node["status"] = "active"
            node["consecutive_errors"] = 0
            node["cooldown_until"] = 0.0
import json as _pool_json
import os as _pool_os
import threading as _pool_threading
import time as _pool_time
import uuid as _pool_uuid
from datetime import datetime as _pool_dt, timezone as _pool_tz

_POOL_LOCK = _pool_threading.Lock()
_POOL_STATE_FILE = _pool_os.path.expanduser(
    "~/alstra-langgraph/alstra-sovereign-core/ledger/router_pool_state.json"
)


def _pool_now_iso() -> str:
    return _pool_dt.now(_pool_tz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pool_default_state() -> dict:
    return {
        "updated_utc": _pool_now_iso(),
        "nodes": {
            "local-gateway-8099": {
                "id": "local-gateway-8099",
                "endpoint": "http://127.0.0.1:8099",
                "model": "alstra-core",
                "status": "active",
                "weight": 100,
                "max_concurrency": 8,
                "active_requests": 0,
                "credits_remaining": 100000.0,
                "success_count": 0,
                "error_count": 0,
                "consecutive_errors": 0,
                "avg_latency_ms": 0.0,
                "cooldown_until": 0.0,
                "last_seen_utc": _pool_now_iso(),
            }
        },
        "leases": {},
    }


def _pool_load() -> dict:
    _pool_os.makedirs(_pool_os.path.dirname(_POOL_STATE_FILE), exist_ok=True)
    if not _pool_os.path.isfile(_POOL_STATE_FILE):
        state = _pool_default_state()
        _pool_save(state)
        return state
    try:
        with open(_POOL_STATE_FILE, "r", encoding="utf-8") as f:
            data = _pool_json.load(f)
        if isinstance(data, dict) and isinstance(data.get("nodes"), dict):
            data.setdefault("leases", {})
            return data
    except Exception:
        pass
    return _pool_default_state()


def _pool_save(state: dict) -> None:
    _pool_os.makedirs(_pool_os.path.dirname(_POOL_STATE_FILE), exist_ok=True)
    state["updated_utc"] = _pool_now_iso()
    tmp_path = _POOL_STATE_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        _pool_json.dump(state, f, indent=2)
    _pool_os.replace(tmp_path, _POOL_STATE_FILE)


def _pool_refresh_cooldowns(state: dict) -> None:
    now_ts = _pool_time.time()
    for node in state.get("nodes", {}).values():
        if node.get("status") == "cooldown" and now_ts >= float(node.get("cooldown_until", 0.0)):
            node["status"] = "active"
            node["consecutive_errors"] = 0
            node["cooldown_until"] = 0.0


def handle_pool_get(path="", query=None):
    query = query or {}
    model_filter = query.get("model")
    status_filter = query.get("status")
    include_draining = str(query.get("include_draining", "true")).lower() in ("1", "true", "yes")

    with _POOL_LOCK:
        state = _pool_load()
        _pool_refresh_cooldowns(state)
        _pool_save(state)

        items = []
        for node in state.get("nodes", {}).values():
            if not include_draining and node.get("status") == "draining":
                continue
            if model_filter and node.get("model") != model_filter:
                continue
            if status_filter and node.get("status") != status_filter:
                continue
            items.append(dict(node))

        active_count = sum(1 for n in items if n.get("status") == "active")
        total_credits = sum(float(n.get("credits_remaining", 0.0)) for n in items)
        total_active_req = sum(int(n.get("active_requests", 0)) for n in items)

        return {
            "status": "ok",
            "handler": "handle_pool_get",
            "path": path,
            "updated_utc": state.get("updated_utc"),
            "summary": {
                "total_nodes": len(items),
                "active_nodes": active_count,
                "active_requests": total_active_req,
                "open_leases": len(state.get("leases", {})),
                "credits_remaining": round(total_credits, 4),
            },
            "pool": items,
        }


def handle_pool_post(path="", payload=None):
    payload = payload or {}
    action = str(payload.get("action") or "").strip().lower()
    if not action:
        if path.endswith("/acquire") or path.endswith("/lease"):
            action = "acquire"
        elif path.endswith("/release") or path.endswith("/report"):
            action = "release"
        elif path.endswith("/drain"):
            action = "drain"
        elif path.endswith("/enable"):
            action = "enable"
        else:
            action = "upsert"

    with _POOL_LOCK:
        state = _pool_load()
        _pool_refresh_cooldowns(state)
        nodes = state.setdefault("nodes", {})
        leases = state.setdefault("leases", {})

        if action in ("upsert", "register"):
            node_id = str(payload.get("id") or payload.get("node_id") or "").strip()
            if not node_id:
                return {"status": "error", "error": "missing_node_id"}
            existing = nodes.get(node_id, {
                "id": node_id,
                "endpoint": "",
                "model": "default",
                "status": "active",
                "weight": 100,
                "max_concurrency": 4,
                "active_requests": 0,
                "credits_remaining": 0.0,
                "success_count": 0,
                "error_count": 0,
                "consecutive_errors": 0,
                "avg_latency_ms": 0.0,
                "cooldown_until": 0.0,
            })
            for field in ("endpoint", "model", "status"):
                if field in payload and payload[field] is not None:
                    existing[field] = payload[field]
            for int_field in ("weight", "max_concurrency"):
                if int_field in payload and payload[int_field] is not None:
                    existing[int_field] = max(0, int(payload[int_field]))
            if "credits_remaining" in payload and payload["credits_remaining"] is not None:
                existing["credits_remaining"] = float(payload["credits_remaining"])
            elif "add_credits" in payload and payload["add_credits"] is not None:
                existing["credits_remaining"] = float(existing.get("credits_remaining", 0.0)) + float(payload["add_credits"])
            existing["last_seen_utc"] = _pool_now_iso()
            nodes[node_id] = existing
            _pool_save(state)
            return {"status": "ok", "action": action, "node": dict(existing)}

        if action in ("acquire", "lease"):
            model_req = payload.get("model")
            cost = max(0.0, float(payload.get("credit_cost", 0.0)))
            candidates = [
                n for n in nodes.values()
                if n.get("status") == "active"
                and int(n.get("weight", 0)) > 0
                and int(n.get("active_requests", 0)) < int(n.get("max_concurrency", 1))
                and float(n.get("credits_remaining", 0.0)) >= cost
                and (not model_req or n.get("model") == model_req)
            ]
            if not candidates:
                return {"status": "error", "error": "no_available_pool_node", "model": model_req}

            # Pick lowest active_requests first, then highest weight
            candidates.sort(key=lambda n: (int(n.get("active_requests", 0)), -int(n.get("weight", 0))))
            chosen = candidates[0]
            chosen["active_requests"] = int(chosen.get("active_requests", 0)) + 1
            chosen["credits_remaining"] = round(float(chosen.get("credits_remaining", 0.0)) - cost, 6)
            chosen["last_seen_utc"] = _pool_now_iso()

            lease_id = str(_pool_uuid.uuid4())
            leases[lease_id] = {
                "lease_id": lease_id,
                "node_id": chosen["id"],
                "cost_reserved": cost,
                "acquired_utc": _pool_now_iso(),
            }
            _pool_save(state)
            return {"status": "ok", "action": "acquire", "lease_id": lease_id, "node": dict(chosen)}

        if action in ("release", "report"):
            lease_id = payload.get("lease_id")
            node_id = payload.get("node_id")
            ok = bool(payload.get("ok", True))
            latency_ms = float(payload.get("latency_ms", 0.0))
            refund_credits = max(0.0, float(payload.get("refund_credits", 0.0)))

            if lease_id and lease_id in leases:
                lease = leases.pop(lease_id)
                node_id = node_id or lease.get("node_id")

            if not node_id or node_id not in nodes:
                return {"status": "error", "error": "unknown_node_or_lease"}

            node = nodes[node_id]
            node["active_requests"] = max(0, int(node.get("active_requests", 0)) - 1)
            if refund_credits:
                node["credits_remaining"] = round(float(node.get("credits_remaining", 0.0)) + refund_credits, 6)
            if latency_ms > 0:
                prev_avg = float(node.get("avg_latency_ms", 0.0))
                node["avg_latency_ms"] = round(latency_ms if prev_avg <= 0 else (prev_avg * 0.8 + latency_ms * 0.2), 2)

            if ok:
                node["success_count"] = int(node.get("success_count", 0)) + 1
                node["consecutive_errors"] = 0
                if node.get("status") == "cooldown":
                    node["status"] = "active"
                    node["cooldown_until"] = 0.0
            else:
                node["error_count"] = int(node.get("error_count", 0)) + 1
                node["consecutive_errors"] = int(node.get("consecutive_errors", 0)) + 1
                cooldown_sec = float(payload.get("cooldown_sec", 30.0))
                if node["consecutive_errors"] >= int(payload.get("max_consecutive_errors", 3)):
                    node["status"] = "cooldown"
                    node["cooldown_until"] = _pool_time.time() + cooldown_sec

            node["last_seen_utc"] = _pool_now_iso()
            _pool_save(state)
            return {"status": "ok", "action": "release", "node": dict(node)}

        if action in ("drain", "enable"):
            node_id = str(payload.get("id") or payload.get("node_id") or "").strip()
            if node_id not in nodes:
                return {"status": "error", "error": "unknown_node_id"}
            nodes[node_id]["status"] = "draining" if action == "drain" else "active"
            if action == "enable":
                nodes[node_id]["consecutive_errors"] = 0
                nodes[node_id]["cooldown_until"] = 0.0
            nodes[node_id]["last_seen_utc"] = _pool_now_iso()
            _pool_save(state)
            return {"status": "ok", "action": action, "node": dict(nodes[node_id])}

        return {"status": "error", "error": f"unsupported_action:{action}"}
