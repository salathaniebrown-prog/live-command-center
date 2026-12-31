import json, os, socket, subprocess, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
MCP = REPO / "mcp-servers"
STAT = REPO / "static"
LOG_FILE = Path(os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")) / "edge_watchdog.log"
COUNT_FILE = STAT / "v513_sweep_count.txt"
PORT_HINTS = {8080:"8080",8090:"8090",8099:"8099",8310:"git_bash_mcp",8321:"mesh_3d",8325:"8325",8330:"8330",8335:"8335",8340:"8340",8350:"8350",8355:"8355"}

def find_script(hint):
    for p in sorted(MCP.glob("*.py")):
        if hint in p.name and "guard" not in p.name and "v51" not in p.name:
            return p
    return None

def heal_all11():
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 5 * 1024 * 1024:
        LOG_FILE.write_bytes(LOG_FILE.read_bytes()[-1048576:])
    sweeps = (int(COUNT_FILE.read_text().strip()) if COUNT_FILE.exists() else 0) + 1
    COUNT_FILE.write_text(str(sweeps))
    healed = list()
    for port, hint in PORT_HINTS.items():
        ok = False
        try:
            with socket.create_connection(("localhost", port), timeout=0.12): ok = True
        except Exception: pass
        if not ok:
            sc = find_script(hint)
            if sc:
                subprocess.Popen(["python3", str(sc)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                healed.append(port)
    out = {"pid": os.getpid(), "sweeps": sweeps, "healed": healed, "ports_monitored": 11, "ts": time.time()}
    (STAT / "v513_guard_state.json").write_text(json.dumps(out))
    return out

if __name__ == "__main__":
    print("V514_ALL11:", heal_all11())
