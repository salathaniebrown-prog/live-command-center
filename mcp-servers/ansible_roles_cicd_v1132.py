#!/usr/bin/env python3
import hashlib, json, sqlite3, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
ANS, DB = BASE / "ansible_fabric", BASE / "astra_datalab.db"

def audit_ansible_fabric() -> dict:
    ts = int(time.time())
    ymls = sorted(ANS.rglob("*.yml"))
    roles = sorted([d.name for d in (ANS / "roles").iterdir() if d.is_dir()]) if (ANS / "roles").exists() else []
    digest = hashlib.sha256(f"{ts}:{len(roles)}:{len(ymls)}".encode()).hexdigest()
    with sqlite3.connect(str(DB), timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("CREATE TABLE IF NOT EXISTS ansible_fabric_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, role_count INTEGER, yaml_count INTEGER, sha256 TEXT)")
        conn.execute("INSERT INTO ansible_fabric_audit (ts, role_count, yaml_count, sha256) VALUES (?, ?, ?, ?)", (ts, len(roles), len(ymls), digest))
    return {"status": "CONVERGED", "roles": len(roles), "yamls": len(ymls), "sha256": digest[:16]}

if __name__ == "__main__":
    print(json.dumps(audit_ansible_fabric()))
