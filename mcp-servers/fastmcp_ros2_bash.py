import json, os, subprocess, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
MESH_MEM = BASE / ".json_vault/robot_mesh_memory.json"

def _sh(cmd: str) -> dict:
    p = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True, timeout=30)
    return {"ok": p.returncode == 0, "rc": p.returncode, "out": p.stdout.strip(), "err": p.stderr.strip()}

try:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("astra-ros2-bash")
except Exception:
    class _Shim:
        def __init__(self): self.tools = {}
        def tool(self):
            def dec(fn): self.tools[fn.__name__] = fn; return fn
            return dec
        def run(self): print(json.dumps({"fastmcp_shim": list(self.tools.keys())}))
    mcp = _Shim()

@mcp.tool()
def bash_ros2_node_loop(topic: str = "/joint_states", payload_json: str = "{}") -> str:
    """Wrap ROS 2 topic/service pub-sub or Bash fallback into JSON."""
    cmd = f"""
    if command -v ros2 >/dev/null 2>&1; then
        ros2 topic pub --once {topic} std_msgs/msg/String '{{data: {json.dumps(payload_json)}}}' >/dev/null 2>&1
        ros2 topic echo --once {topic} 2>/dev/null | head -n 20
    else
        echo '{{"mode":"sim-ros2-loop","topic":"{topic}","echo":{payload_json},"ts":{time.time()}}}'
    fi
    """
    return json.dumps(_sh(cmd))

@mcp.tool()
def build_colcon_and_learn_mesh(ws_dir: str = "~/ros2_ws") -> str:
    """Run automated colcon build/test via Bash and update robot mesh memory JSON."""
    res = _sh(f"bash {BASE}/mcp-servers/ros2_mesh_builder.sh {ws_dir}")
    MESH_MEM.parent.mkdir(parents=True, exist_ok=True)
    mem = json.loads(MESH_MEM.read_text()) if MESH_MEM.exists() else {"runs": []}
    mem["runs"].append({"ts": round(time.time(), 1), "ok": res["ok"], "summary": res["out"][-300:]})
    mem["runs"] = mem["runs"][-25:]
    MESH_MEM.write_text(json.dumps(mem, indent=2))
    return json.dumps({"build": res, "mesh_memory_entries": len(mem["runs"])})

if __name__ == "__main__":
    mcp.run() if "--stdio" in __import__("sys").argv else print("{\"fastmcp_ros2_bash\":\"READY\"}")
