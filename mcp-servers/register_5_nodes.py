import json
from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/autopilot_overnight.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/autopilot_overnight.json\n")

state_p = base / "mesh_state.json"
nodes = json.loads(state_p.read_text()) if state_p.exists() else {}
five_stack = {
    "carbon-node": {"host": "127.0.0.1", "port": 8330, "role": "Carbon Core"},
    "astra-ws-hub": {"host": "127.0.0.1", "port": 8088, "role": "Astra Telemetry"},
    "alstra-core": {"host": "127.0.0.1", "port": 8090, "role": "Alstra Engine"},
    "neon-node": {"host": "127.0.0.1", "port": 8331, "role": "Neon Mesh"},
    "hydrogen-node": {"host": "127.0.0.1", "port": 8332, "role": "Hydrogen Spine"},
}
nodes.update(five_stack)
state_p.write_text(json.dumps(nodes, indent=2) + "\n")
print("5_NODES_REGISTERED_IN_3D_MESH")
