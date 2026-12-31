import base64, json, os, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV_F = BASE / ".env.llm"
VAULT = BASE / ".json_vault"

def load_cw_env():
    if ENV_F.exists():
        for line in ENV_F.read_text(errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def cw_headers():
    load_cw_env()
    cid = os.getenv("CW_COMPANY_ID", "")
    pub = os.getenv("CW_PUBLIC_KEY", "")
    prv = os.getenv("CW_PRIVATE_KEY", "")
    client_id = os.getenv("CW_CLIENT_ID", "")
    token = base64.b64encode(f"{cid}+{pub}:{prv}".encode()).decode()
    return {
        "Authorization": f"Basic {token}",
        "clientId": client_id,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

def sync_connectwise_tickets(limit: int = 15):
    load_cw_env()
    base_url = os.getenv("CW_BASE_URL", "https://myconnectwise.net").rstrip("/")
    cid = os.getenv("CW_COMPANY_ID", "")
    if not cid or cid == "your_company_id":
        snap = {"source": "CW_STANDBY_CONFIG", "open_tickets": 0, "boards": ["MSP-NOC", "GSO-FIELD"], "tickets": [], "ts": int(time.time())}
    else:
        url = f"{base_url}/service/tickets?conditions=closedFlag=false&pageSize={limit}"
        req = urllib.request.Request(url, headers=cw_headers())
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                items = json.loads(r.read().decode())
            tickets = [{"id": t.get("id"), "summary": t.get("summary"), "status": t.get("status", {}).get("name"), "company": t.get("company", {}).get("name")} for t in items]
            snap = {"source": "CONNECTWISE_LIVE", "open_tickets": len(tickets), "tickets": tickets, "ts": int(time.time())}
        except Exception as ex:
            snap = {"source": "CONNECTWISE_ERROR", "error": str(ex), "open_tickets": 0, "ts": int(time.time())}
    VAULT.mkdir(exist_ok=True)
    (VAULT / "cw_msp_tickets.json").write_text(json.dumps(snap, indent=2) + "\n")
    return snap

if __name__ == "__main__":
    print(json.dumps(sync_connectwise_tickets(), indent=2))
