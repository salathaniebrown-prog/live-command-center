import os

def _alstra_html_ui():
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if os.path.exists(p) else b"<h1>HUD MISSING</h1>"
#!/usr/bin/env python3
import json, os
from pathlib import Path

HOME = Path.home()
STATE_FILE = HOME / "live-command-center" / "state" / "command_center_pc.json"
SKIP = {".git", ".cache", "node_modules", "venv", ".venv", "__pycache__"}

found = []
for root, dirs, files in os.walk(HOME):
    dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
    depth = len(Path(root).relative_to(HOME).parts)
    if depth > 3:
        dirs[:] = []
        continue
    for fn in sorted(files):
        if fn.endswith((".py", ".sh")) and fn not in {"pc_core.py", "pc_server.py", "wire_scripts.py"}:
            found.append(str(Path(root) / fn))

def pick(keywords):
    return [p for p in found if any(k in os.path.basename(p).lower() for k in keywords)]

alstra_files = pick(["alstra", "astra", "nexus", "8088", "8090"])
mesh_files = pick(["mesh", "bridge", "8220", "8240", "cockpit"])
eagle_files = pick(["eagle", "8766", "chronicle", "telemetry"])

print("=== DISCOVERED SCRIPTS (" + str(len(found)) + ") ===")
for p in found[:20]:
    print(" -> " + p)

def build_launch_cmd(paths, fallback_label):
    if not paths:
        return "echo 'No matching scripts found for " + fallback_label + "'"
    parts = []
    for p in paths[:4]:
        runner = "bash" if p.endswith(".sh") else "python3"
        log = str(HOME / "live-command-center" / "state" / (os.path.basename(p) + ".log"))
        parts.append("nohup " + runner + " \"" + p + "\" > \"" + log + "\" 2>&1 &")
    return " ".join(parts) + " sleep 1; pgrep -fa 'python3|bash' | head -n 5"

if STATE_FILE.exists():
    state = json.loads(STATE_FILE.read_text("utf-8"))
else:
    state = {"workflows": [], "events": []}

wf_map = {
    "wf-1": ("Start Alstra/Astra (" + str(len(alstra_files)) + " scripts)", build_launch_cmd(alstra_files, "Alstra/Astra")),
    "wf-2": ("Start Mesh/Bridge (" + str(len(mesh_files)) + " scripts)", build_launch_cmd(mesh_files, "Mesh")),
    "wf-3": ("Start Eagle Eyes (" + str(len(eagle_files)) + " scripts)", build_launch_cmd(eagle_files, "Eagle Eyes")),
}

for wf in state.get("workflows", []):
    if wf.get("id") in wf_map:
        wf["name"], wf["cmd"] = wf_map[wf["id"]]
        wf["status"] = "WIRED"
        wf["output"] = "Mapped: " + ", ".join(os.path.basename(x) for x in (alstra_files if wf["id"]=="wf-1" else mesh_files if wf["id"]=="wf-2" else eagle_files)[:3]) or "None matched"

tmp = STATE_FILE.with_suffix(".tmp")
tmp.write_text(json.dumps(state, indent=2), "utf-8")
os.replace(tmp, STATE_FILE)
print("[OK] Workflow cards updated in " + str(STATE_FILE))
