#!/usr/bin/env python3
import json
from pathlib import Path
from vm_mesh_rpc_v1122 import handle_rpc

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Nexus-Token",
}

def dispatch_http_rpc(raw_body: str) -> tuple[int, dict, str]:
    try:
        req = json.loads(raw_body or "{}")
        res = handle_rpc(req)
        return 200, CORS_HEADERS, json.dumps(res)
    except Exception as exc:
        err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        return 400, CORS_HEADERS, json.dumps(err)

if __name__ == "__main__":
    mcp = Path.home() / "projects/GIT-BASH/mcp-servers/git_bash_mcp.py"
    if mcp.exists():
        txt = mcp.read_text(encoding="utf-8", errors="ignore")
        if "rpc_cors_bridge_v1143" not in txt:
            txt += "\n# v1143 CORS + /rpc Bridge\nfrom rpc_cors_bridge_v1143 import CORS_HEADERS, dispatch_http_rpc\n"
            mcp.write_text(txt, encoding="utf-8")
    code, hdrs, out = dispatch_http_rpc('{"jsonrpc":"2.0","id":1143,"method":"mesh.evpn_status"}')
    print(f"HTTP_{code} | CORS={hdrs['Access-Control-Allow-Origin']} | BODY={out}")
