import json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "projects/GIT-BASH/mcp-servers"))
from fastmcp_ros2_bash import bash_ros2_node_loop, build_colcon_and_learn_mesh

TOOLS_MAP = {
    "bash_ros2_node_loop": bash_ros2_node_loop,
    "build_colcon_and_learn_mesh": build_colcon_and_learn_mesh,
}

TOOL_SCHEMAS = [
    {
        "name": "bash_ros2_node_loop",
        "description": "Wrap ROS 2 topic/service pub-sub or Bash fallback into JSON.",
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"},
                "payload_json": {"type": "string"},
            },
        },
    },
    {
        "name": "build_colcon_and_learn_mesh",
        "description": "Run automated colcon build/test via Bash and update robot mesh memory JSON.",
        "input_schema": {
            "type": "object",
            "properties": {"ws_dir": {"type": "string"}},
        },
    },
]

def run_agent_loop(prompt: str):
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    base_url = os.getenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:11434")
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key or "local-proxy", base_url=None if api_key else base_url)
        msgs = [{"role": "user", "content": prompt}]
        for _ in range(4):
            res = client.messages.create(
                model=os.getenv("ASTRA_MODEL", "claude-sonnet-4-6" if api_key else "llama3.1"),
                max_tokens=512,
                tools=TOOL_SCHEMAS,
                messages=msgs,
            )
            if res.stop_reason != "tool_use":
                text = " ".join(b.text for b in res.content if getattr(b, "type", "") == "text")
                return {"mode": "anthropic-sdk", "reply": text}
            msgs.append({"role": "assistant", "content": res.content})
            tool_results = []
            for b in res.content:
                if getattr(b, "type", "") == "tool_use":
                    out = TOOLS_MAP[b.name](**(b.input or {}))
                    tool_results.append({"type": "tool_result", "tool_use_id": b.id, "content": str(out)})
            msgs.append({"role": "user", "content": tool_results})
    except Exception as e:
        r1 = json.loads(bash_ros2_node_loop("/joint_states", '{"cmd":"sync_mesh"}'))
        r2 = json.loads(build_colcon_and_learn_mesh())
        return {"mode": "offline-bash-fallback", "note": str(e), "ros2": r1, "colcon": r2}

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Publish /joint_states sync and run colcon mesh build."
    print(json.dumps(run_agent_loop(q), indent=2))
