#!/usr/bin/env python3
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path.home() / "projects" / "GIT-BASH" / "mcp-servers"
TMP = Path(os.environ.get("TMPDIR") or os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp")
TMP.mkdir(parents=True, exist_ok=True)
STATE_FILE = TMP / "wd_8330_state.json"

host_8321 = BASE / "mesh_3d_8321_host.py"
if not host_8321.exists():
    host_8321 = BASE / "host_8321.py"

TARGETS = {
    "8321": {"url": "http://127.0.0.1:8321/", "script": host_8321, "log": TMP / "mesh_8321.log"},
    "8330": {"url": "http://127.0.0.1:8330/health", "script": BASE / "astra_177b_8330.py", "log": TMP / "astra_8330.log"},
    "8345": {"url": "http://127.0.0.1:8345/", "script": BASE / "dc_beta_8345.py", "log": TMP / "dc_beta_8345.log"}
}

state = {"wd_pid": os.getpid(), "restarts_8321": 0, "restarts_8330": 0, "restarts_8345": 0, "last_heal_ts": 0}

def probe(u):
    try:
        with urllib.request.urlopen(u, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False

while True:
    for port, cfg in TARGETS.items():
        if not probe(cfg["url"]) and cfg["script"].exists():
            with open(cfg["log"], "ab") as lf:
                subprocess.Popen([sys.executable, str(cfg["script"])], stdout=lf, stderr=lf, start_new_session=True)
            state[f"restarts_{port}"] += 1
            state["last_heal_ts"] = int(time.time())
            state[f"status_{port}"] = "HEALED"
        else:
            state[f"status_{port}"] = "HEALTHY"
    try:
        STATE_FILE.write_text(json.dumps(state))
    except Exception:
        pass
    time.sleep(10)
