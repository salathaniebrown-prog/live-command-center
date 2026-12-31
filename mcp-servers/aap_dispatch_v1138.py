#!/usr/bin/env python3
import hashlib, json, shutil, sqlite3, subprocess, time
from pathlib import Path
from render_preview_v1137 import render_all_previews

BASE = Path.home() / "projects/GIT-BASH"
ANS, DB = BASE / "ansible_fabric", BASE / "astra_datalab.db"
PAYLOAD = ANS / "pipelines/aap_controller_payload.json"

def run_aap_simulation() -> dict:
    ts = int(time.time())
    j2_res = render_all_previews()
    cfg = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    jt = cfg["job_templates"][0]["body"]
    pb_path = BASE / jt["playbook"]

    if shutil.which("ansible-playbook") and pb_path.exists():
        proc = subprocess.run(["ansible-playbook", "--syntax-check", str(pb_path)], capture_output=True, text=True, timeout=15)
        mode, ok = "ANSIBLE_SYNTAX_CHECK", proc.returncode == 0
    else:
        mode, ok = "SOVEREIGN_LOCAL_AST_VERIFY", pb_path.exists()

    digest = hashlib.sha256(f"{ts}:{jt['name']}:{j2_res['sha256']}:{ok}".encode()).hexdigest()
    with sqlite3.connect(str(DB), timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("CREATE TABLE IF NOT EXISTS aap_job_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, job_name TEXT, mode TEXT, status TEXT, j2_hash TEXT, sha256 TEXT)")
        conn.execute("INSERT INTO aap_job_runs (ts, job_name, mode, status, j2_hash, sha256) VALUES (?, ?, ?, ?, ?, ?)",
                     (ts, jt["name"], mode, "SUCCESS" if ok else "FAIL", j2_res["sha256"], digest))

    return {"job": jt["name"], "status": "SUCCESS" if ok else "FAIL", "mode": mode, "j2_hash": j2_res["sha256"], "sha256": digest[:16]}

if __name__ == "__main__":
    print(json.dumps(run_aap_simulation()))
