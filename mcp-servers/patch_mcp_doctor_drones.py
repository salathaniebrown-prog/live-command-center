from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
mcp_p = base / "git_bash_mcp.py"
txt = mcp_p.read_text()

if "run_stack_doctor" not in txt:
    tools = '''
@mcp.tool()
def run_stack_doctor() -> dict:
    """Run full-stack diagnostics across Python modules, crypto ABI backend, NASA GIBS texture, and local ports."""
    from stack_doctor import run_full_doctor
    return run_full_doctor()

@mcp.tool()
def command_ai_drone_swarm(mode: str = "ORBIT_PATROL") -> dict:
    """Command and step the 3-UAV AI autonomous aerial mesh (ORBIT_PATROL, RTL_HOLD, ISS_SYNC) with Ed25519 telemetry."""
    from drone_flock_swarm import step_ai_drone_swarm
    return step_ai_drone_swarm(mode)
'''
    mcp_p.write_text(txt.replace('if __name__ == "__main__":', tools + '\nif __name__ == "__main__":'))
    print("MCP_DOCTOR_AND_DRONES_PATCHED")
