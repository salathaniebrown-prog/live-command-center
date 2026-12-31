import json, os, socket, subprocess, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"
PORTS = (8080, 8090, 8099, 8310, 8321, 8325, 8330, 8335, 8340, 8350, 8355)
KEY_PROCS = {8310: "git_bash_mcp.py", 8321: "mesh_3d.py", 8325: "hypermesh_8325.py"}
COUNT_FILE = STAT / "v513_sweep_count.txt"

def heal_ports_and_pid():
    sweeps = (int(COUNT_FILE.read_text().strip()) if COUNT_FILE.exists() else 0) + 1
    COUNT_FILE.write_text(str(sweeps))
    healed = list()
    for p in PORTS:
        ok = False
        try:
            with socket.create_connection(("localhost", p), timeout=0.12):
                ok = True
        except Exception:
            pass
        if not ok and p in KEY_PROCS:
            script = REPO / "mcp-servers" / KEY_PROCS[p]
            if script.exists():
                subprocess.Popen(["python3", str(script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                healed.append(p)
    out = {"pid": os.getpid(), "sweeps": sweeps, "healed": healed, "ts": time.time()}
    (STAT / "v513_guard_state.json").write_text(json.dumps(out))
    return out

if __name__ == "__main__":
    print("V513_GUARD:", heal_ports_and_pid())
