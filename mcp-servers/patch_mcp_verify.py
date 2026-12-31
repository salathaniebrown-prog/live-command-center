from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
mcp_p = base / "git_bash_mcp.py"
txt = mcp_p.read_text()

if "verify_ed25519_proof" not in txt:
    tool_code = '''
@mcp.tool()
def verify_ed25519_proof(payload_json: str = "") -> dict:
    """Verify Ed25519 signature of sat_proof_pulse.json or any signed JSON payload."""
    import json
    from ed25519_signer import verify_payload
    if payload_json.strip():
        obj = json.loads(payload_json)
    else:
        f = BASE / "sat_proof_pulse.json"
        obj = json.loads(f.read_text()) if f.exists() else {}
    return verify_payload(obj)
'''
    mcp_p.write_text(txt.replace('if __name__ == "__main__":', tool_code + '\nif __name__ == "__main__":'))
    print("MCP_VERIFY_TOOL_PATCHED")
