#!/usr/bin/env python3
import hashlib, json, sqlite3, sys, time
from pathlib import Path
from storage_lvm_prism_v1124 import evaluate_storage_and_trigger
from event_sdwan_orch_v1125 import sync_orchestration_fabric

DB = Path.home() / "projects/GIT-BASH/astra_datalab.db"

def ingest_webhook(event: dict) -> dict:
    ts = int(time.time())
    source = event.get("source", "Nutanix-X-Play")
    alert = event.get("alert", "STORAGE_UTIL_CRITICAL")
    util = float(event.get("util_pct", 88.0))

    storage_res = evaluate_storage_and_trigger() if util >= 85.0 else {"status": "NOMINAL"}
    sdwan_res = sync_orchestration_fabric()

    record = {
        "ts": ts,
        "source": source,
        "alert": alert,
        "util_pct": util,
        "storage_action": storage_res,
        "sdwan_sync": sdwan_res,
        "execution_mode": "LOCAL_LIVE_RUNTIME",
    }
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    record["sha256"] = digest

    with sqlite3.connect(DB, timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""CREATE TABLE IF NOT EXISTS live_webhook_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, source TEXT, alert TEXT, util_pct REAL, sha256 TEXT
        )""")
        conn.execute("INSERT INTO live_webhook_events (ts, source, alert, util_pct, sha256) VALUES (?, ?, ?, ?, ?)",
                     (ts, source, alert, util, digest))

    return record

if __name__ == "__main__":
    raw = sys.argv[1] if len(sys.argv) > 1 else '{"source":"ServiceNow-Workflow-Studio","alert":"LUN_88_PCT","util_pct":88.5}'
    print(json.dumps(ingest_webhook(json.loads(raw))))
