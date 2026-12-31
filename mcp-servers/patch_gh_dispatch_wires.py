from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Wire POST /api/gh_dispatch into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/gh_dispatch" not in mtxt:
    mtxt = mtxt.replace(
        "from rf_anomaly_guard import evaluate_rf_anomalies, reset_rf_baseline",
        "from rf_anomaly_guard import evaluate_rf_anomalies, reset_rf_baseline\nfrom gh_workflow_dispatch import dispatch_github_workflow",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/rf_lock":',
        'if self.path == "/api/gh_dispatch": return self.send_raw(json.dumps(dispatch_github_workflow(req.get("target", "ci"))).encode(), "application/json")\n        if self.path == "/api/rf_lock":',
    )
    m3d.write_text(mtxt)

# 2. Expose trigger_github_workflow as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "trigger_github_workflow" not in gtxt:
    tool = '''
@mcp.tool()
def trigger_github_workflow(target: str = "ci") -> dict:
    """Trigger GitHub Actions workflow ('ci' for AST/Mesh gate or 'release' for weekly signed Omni-Artifact release)."""
    from gh_workflow_dispatch import dispatch_github_workflow
    return dispatch_github_workflow(target)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

print("GH_WORKFLOW_DISPATCH_WIRED_OK")
