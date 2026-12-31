from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/cisa_kev_full_catalog.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/cisa_kev_full_catalog.json\n")

# 1. Expose search_cisa_kev as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "search_cisa_kev" not in gtxt:
    tool = '''
@mcp.tool()
def search_cisa_kev(query: str = "", ransomware_only: bool = False, limit: int = 10) -> dict:
    """Search and inspect CISA's live Known Exploited Vulnerabilities (KEV) catalog by CVE ID, vendor, or product with Ed25519 signing."""
    from kev_inspector import query_cisa_kev
    return query_cisa_kev(query=query, ransomware_only=ransomware_only, limit=limit)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 2. Wire POST /api/kev_search into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/kev_search" not in mtxt:
    mtxt = mtxt.replace(
        "from oscal_vault_mailer import archive_and_email_oscal",
        "from oscal_vault_mailer import archive_and_email_oscal\nfrom kev_inspector import query_cisa_kev",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/oscal_vault_mail":',
        'if self.path == "/api/kev_search": return self.send_raw(json.dumps(query_cisa_kev(req.get("query", ""), bool(req.get("ransomware_only", False)), int(req.get("limit", 10)))).encode(), "application/json")\n        if self.path == "/api/oscal_vault_mail":',
    )
    m3d.write_text(mtxt)

print("KEV_INSPECTOR_MCP_AND_API_WIRED")
