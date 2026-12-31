from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add MCP tool to git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
mtxt = mcp_p.read_text()
if "synthesize_omni_artifact" not in mtxt:
    tool = '''
@mcp.tool()
def synthesize_omni_artifact() -> dict:
    """Fuse all 7 ecosystem domains (3D Spatial, Orbital, UAV Swarm, Solar, Quad-AI, Crypto, AST Core) into one signed Omni-Artifact."""
    from omni_artifact_forge import forge_omni_artifact
    return forge_omni_artifact()
'''
    mcp_p.write_text(mtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 2. Add GET /api/omni_artifact to mesh_3d.py
m3d = base / "mesh_3d.py"
wtxt = m3d.read_text()
if "/api/omni_artifact" not in wtxt:
    wtxt = wtxt.replace(
        "from stack_doctor import run_full_doctor",
        "from stack_doctor import run_full_doctor\nfrom omni_artifact_forge import forge_omni_artifact",
    )
    wtxt = wtxt.replace(
        'if self.path == "/api/doctor":',
        'if self.path == "/api/omni_artifact":\n            return self.send_raw(json.dumps(forge_omni_artifact()).encode(), "application/json")\n        if self.path == "/api/doctor":',
    )
    m3d.write_text(wtxt)
print("OMNI_ARTIFACT_WIRED_OK")
