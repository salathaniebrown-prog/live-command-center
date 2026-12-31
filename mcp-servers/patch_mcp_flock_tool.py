from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
mcp_p = base / "git_bash_mcp.py"
txt = mcp_p.read_text()

if "set_satellite_flock_camera" not in txt:
    tool_code = '''
@mcp.tool()
def set_satellite_flock_camera(mode: str = "SAT_FLOCK_LOCK", target: str = "ISS_NADIR", zoom: float = 5.4) -> dict:
    """Snap the 3D satellite camera between ISS_NADIR, GREENSBORO_NADIR, or FREE with GSD resolution sync."""
    from satellite_flock_cam import compute_flock_state
    return compute_flock_state({"mode": mode, "target": target, "zoom": zoom, "locked": mode != "FREE"})
'''
    mcp_p.write_text(txt.replace('if __name__ == "__main__":', tool_code + '\nif __name__ == "__main__":'))
    print("MCP_FLOCK_CAMERA_TOOL_PATCHED")
