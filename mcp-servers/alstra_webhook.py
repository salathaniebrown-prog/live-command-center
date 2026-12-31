import hashlib, hmac, json, os, time
from pathlib import Path
from llm_router import run_tri_model_council
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
ALSTRA_DIR = Path.home() / "alstra-workspace"
ALSTRA_DIR.mkdir(parents=True, exist_ok=True)
OUTBOX = ALSTRA_DIR / "alstra_council_outbox.json"
EVENTS_LOG = BASE / "alstra_webhook_events.jsonl"

def handle_alstra_webhook(req: dict) -> dict:
    task = str(req.get("task") or req.get("prompt") or "Audit Alstra workspace + 3D mesh state").strip()
    source = str(req.get("source") or "alstra-core:8090").strip()
    auto_email = bool(req.get("email", False))

    council_res = run_tri_model_council(f"[{source}] {task}", email_receipt=auto_email)
    record = {
        "bridge": "ALSTRA-BIDIRECTIONAL-WEBHOOK-V1",
        "epoch": int(time.time()),
        "source": source,
        "task": task,
        "auto_email": auto_email,
        "council": council_res,
    }
    record.update(sign_payload(record))

    OUTBOX.write_text(json.dumps(record, indent=2) + "\n")
    with EVENTS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"epoch": record["epoch"], "source": source, "task": task, "sig": record.get("ed25519_sig", "")[:16]}) + "\n")
    return record

if __name__ == "__main__":
    print(json.dumps({"ok": True, "outbox": str(OUTBOX)}, indent=2))
