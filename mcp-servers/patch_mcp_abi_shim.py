from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
cc = base / "crypto_compat.py"
txt = cc.read_text()

shim_block = """
if not HAS_RUST_CRYPTO:
    import sys, types
    c_mod = types.ModuleType("cryptography")
    c_exc = types.ModuleType("cryptography.exceptions")
    class InvalidTag(Exception): pass
    class UnsupportedAlgorithm(Exception): pass
    c_exc.InvalidTag = InvalidTag
    c_exc.UnsupportedAlgorithm = UnsupportedAlgorithm
    c_mod.exceptions = c_exc
    sys.modules.setdefault("cryptography", c_mod)
    sys.modules.setdefault("cryptography.exceptions", c_exc)
"""

if "InvalidTag" not in txt:
    cc.write_text(txt + "\n" + shim_block.lstrip())

mcp_p = base / "git_bash_mcp.py"
mtxt = mcp_p.read_text()
if "import crypto_compat" not in mtxt:
    mtxt = mtxt.replace(
        "from mcp.server.fastmcp import FastMCP",
        "import sys; sys.path.insert(0, '/data/data/com.termux/files/home/projects/GIT-BASH/mcp-servers'); import crypto_compat\nfrom mcp.server.fastmcp import FastMCP",
    )
    mcp_p.write_text(mtxt)
print("MCP_ABI_SHIM_PATCHED")
