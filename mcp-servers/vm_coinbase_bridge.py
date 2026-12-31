import os, time, json, secrets, sqlite3, socket, urllib.request, urllib.error
from pathlib import Path

BASE = Path.home() / "projects" / "GIT-BASH"
ENV_FILE = Path.home() / ".astra_sentinel.env"
DB_PATH = BASE / "astra_datalab.db"

def load_sentinel_env():
    cfg = {
        "COINBASE_API_KEY": os.environ.get("COINBASE_API_KEY", "").strip(),
        "COINBASE_API_SECRET": os.environ.get("COINBASE_API_SECRET", "").strip(),
        "COINBASE_ACCOUNT_ID": os.environ.get("COINBASE_ACCOUNT_ID", "").strip(),
        "COINBASE_SANDBOX_MODE": os.environ.get("COINBASE_SANDBOX_MODE", "true").strip(),
        "COINBASE_MAX_ORDER_USD": os.environ.get("COINBASE_MAX_ORDER_USD", "50.0").strip(),
        "COINBASE_ALLOWED_PAIRS": os.environ.get("COINBASE_ALLOWED_PAIRS", "BTC-USD,ETH-USD,SOL-USD").strip(),
    }
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k in cfg and not cfg[k]:
                cfg[k] = v.strip().strip('"').strip("'")
    if "\\n" in cfg["COINBASE_API_SECRET"]:
        cfg["COINBASE_API_SECRET"] = cfg["COINBASE_API_SECRET"].replace("\\n", "\n")
    return cfg

def build_cdp_jwt(api_key, api_secret, method, host, path):
    try:
        import jwt
        from cryptography.hazmat.primitives import serialization
        key_obj = serialization.load_pem_private_key(api_secret.encode("utf-8"), password=None)
        now = int(time.time())
        payload = {
            "sub": api_key,
            "iss": "cdp",
            "nbf": now,
            "exp": now + 120,
            "uri": f"{method.upper()} {host}{path}",
        }
        headers = {"kid": api_key, "nonce": secrets.token_hex(16)}
        return jwt.encode(payload, key_obj, algorithm="ES256", headers=headers)
    except Exception:
        return None

def record_sync_event(ts, mode, status, btc_price, account_count):
    if not DB_PATH.exists():
        return
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS coinbase_vm_sync_ledger ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, vm_host TEXT, "
        "mode TEXT, status TEXT, btc_usd REAL, accounts INTEGER)"
    )
    conn.execute(
        "INSERT INTO coinbase_vm_sync_ledger (ts, vm_host, mode, status, btc_usd, accounts) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (ts, socket.gethostname(), mode, status, btc_price, account_count),
    )
    conn.execute(
        "DELETE FROM coinbase_vm_sync_ledger WHERE id NOT IN ("
        "SELECT id FROM coinbase_vm_sync_ledger ORDER BY id DESC LIMIT 500)"
    )
    conn.commit()
    conn.close()

def evaluate_bot_order(product_id, side, usd_amount):
    cfg = load_sentinel_env()
    sandbox = cfg["COINBASE_SANDBOX_MODE"].lower() == "true"
    max_usd = float(cfg["COINBASE_MAX_ORDER_USD"] or 50.0)
    allowed = [p.strip().upper() for p in cfg["COINBASE_ALLOWED_PAIRS"].split(",") if p.strip()]
    pair = product_id.strip().upper()

    if pair not in allowed:
        return {"approved": False, "reason": f"PAIR_BLOCKED:{pair}", "allowed_pairs": allowed}
    if float(usd_amount) <= 0 or float(usd_amount) > max_usd:
        return {"approved": False, "reason": f"EXCEEDS_MAX_ORDER_USD:{usd_amount}>{max_usd}", "max_order_usd": max_usd}
    if not sandbox and (not cfg["COINBASE_API_KEY"] or not cfg["COINBASE_API_SECRET"]):
        return {"approved": False, "reason": "MISSING_LIVE_CREDENTIALS"}

    return {
        "approved": True,
        "execution_mode": "SANDBOX_SIMULATED" if sandbox else "LIVE_GUARDED",
        "product_id": pair,
        "side": side.upper(),
        "usd_amount": float(usd_amount),
        "max_order_usd": max_usd,
    }

def get_bot_status():
    cfg = load_sentinel_env()
    sandbox = cfg["COINBASE_SANDBOX_MODE"].lower() == "true"
    max_usd = float(cfg["COINBASE_MAX_ORDER_USD"] or 50.0)
    allowed = [p.strip().upper() for p in cfg["COINBASE_ALLOWED_PAIRS"].split(",") if p.strip()]
    recent_runs = []
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
            rows = conn.execute(
                "SELECT id, ts, mode, status, btc_usd, accounts FROM coinbase_vm_sync_ledger ORDER BY id DESC LIMIT 5"
            ).fetchall()
            conn.close()
            recent_runs = [dict(zip(["id", "ts", "mode", "status", "btc_usd", "accounts"], r)) for r in rows]
        except Exception:
            pass
    return {
        "ok": True,
        "ts": int(time.time()),
        "vm_host": socket.gethostname(),
        "guard_posture": "SANDBOX_LOCKED" if sandbox else "LIVE_CAP_ENFORCED",
        "sandbox_lock": sandbox,
        "max_order_usd": max_usd,
        "allowed_pairs": allowed,
        "credentials_loaded": bool(cfg["COINBASE_API_KEY"] and cfg["COINBASE_API_SECRET"]),
        "sample_guard_check": evaluate_bot_order("BTC-USD", "BUY", min(10.0, max_usd)),
        "recent_sync_ledger": recent_runs,
    }

def sync_coinbase_vm():
    ts = int(time.time())
    cfg = load_sentinel_env()
    api_key = cfg["COINBASE_API_KEY"]
    api_secret = cfg["COINBASE_API_SECRET"]
    account_id = cfg["COINBASE_ACCOUNT_ID"]
    sandbox = cfg["COINBASE_SANDBOX_MODE"].lower() == "true"

    try:
        from coinbase.rest import RESTClient
        sdk_installed = True
    except ImportError:
        sdk_installed = False

    if not api_key or not api_secret:
        res = {
            "ok": True,
            "ts": ts,
            "vm_host": socket.gethostname(),
            "sdk_installed": sdk_installed,
            "mode": "SANDBOX" if sandbox else "LIVE",
            "status": "AWAITING_CDP_KEYS",
            "key_configured": False,
            "env_file": str(ENV_FILE),
        }
        record_sync_event(ts, res["mode"], "AWAITING_CDP_KEYS", 0.0, 0)
        return res

    if sdk_installed:
        try:
            from coinbase.rest import RESTClient
            client = RESTClient(api_key=api_key, api_secret=api_secret)
            accts = client.get_accounts(limit=25)
            acct_list = getattr(accts, "accounts", []) or []
            product = client.get_product("BTC-USD")
            btc_price = float(getattr(product, "price", 0.0) or 0.0)
            res = {
                "ok": True,
                "ts": ts,
                "vm_host": socket.gethostname(),
                "engine": "coinbase-advanced-py",
                "mode": "SANDBOX" if sandbox else "LIVE",
                "status": "CONNECTED_SYNCED",
                "btc_usd": btc_price,
                "account_count": len(acct_list),
            }
            record_sync_event(ts, res["mode"], "CONNECTED_SYNCED", btc_price, len(acct_list))
            return res
        except Exception as exc:
            sdk_err = str(exc)[:140]
    else:
        sdk_err = "SDK_NOT_INSTALLED"

    host = "https://coinbase.com" if account_id else "https://coinbase.com"
    path = f"/platform/v2/accounts/{account_id}" if account_id else "/api/v3/brokerage/accounts"
    token = build_cdp_jwt(api_key, api_secret, "GET", host, path)
    if not token:
        res = {
            "ok": False,
            "ts": ts,
            "vm_host": socket.gethostname(),
            "status": "JWT_SIGNER_UNAVAILABLE",
            "sdk_note": sdk_err,
            "hint": "Install coinbase-advanced-py or PyJWT+cryptography",
        }
        record_sync_event(ts, "ERROR", "JWT_SIGNER_UNAVAILABLE", 0.0, 0)
        return res

    try:
        req = urllib.request.Request(
            f"https://{host}{path}",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        acct_count = len(body.get("accounts", [])) if isinstance(body, dict) and "accounts" in body else 1
        res = {
            "ok": True,
            "ts": ts,
            "vm_host": socket.gethostname(),
            "engine": "cdp-es256-jwt-direct",
            "endpoint": f"https://{host}{path}",
            "status": "CONNECTED_SYNCED",
            "account_count": acct_count,
        }
        record_sync_event(ts, "JWT_DIRECT", "CONNECTED_SYNCED", 0.0, acct_count)
        return res
    except urllib.error.HTTPError as he:
        res = {
            "ok": False,
            "ts": ts,
            "status": f"HTTP_{he.code}",
            "endpoint": f"https://{host}{path}",
            "detail": he.read().decode("utf-8", errors="ignore")[:180],
        }
        record_sync_event(ts, "ERROR", f"HTTP_{he.code}", 0.0, 0)
        return res
    except Exception as exc:
        res = {"ok": False, "ts": ts, "status": "NETWORK_ERROR", "error": str(exc)[:180]}
        record_sync_event(ts, "ERROR", "NETWORK_ERROR", 0.0, 0)
        return res

if __name__ == "__main__":
    print(json.dumps({"sync": sync_coinbase_vm(), "bot_guard": get_bot_status()}, indent=2))
