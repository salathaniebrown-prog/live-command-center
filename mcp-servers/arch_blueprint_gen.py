import ast, json, time
from pathlib import Path
from code_transfer_mesh import run_self_correcting_breakdown

REPO = Path.home() / "projects/GIT-BASH"
BASE = REPO / "mcp-servers"
ARCH_MD = REPO / "ARCHITECTURE.md"

def generate_architecture_md() -> dict:
    cm = run_self_correcting_breakdown()
    mcp_src = (BASE / "git_bash_mcp.py").read_text(errors="ignore")
    tree = ast.parse(mcp_src)

    mcp_tools = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and getattr(dec.func, "attr", "") == "tool":
                    doc = ast.get_docstring(node) or ""
                    mcp_tools.append({"name": node.name, "doc": doc.splitlines()[0] if doc else ""})

    lines = [
        "# GIT-BASH // ALSTRA & ASTRA Risk Operations Center — System Architecture",
        "",
        f"- **Generated:** {time.strftime('%Y-%m-%d %H:%M:%S %Z')}",
        f"- **Hub Coordinates:** Greensboro, NC (`36.0726°N, -79.7920°W`)",
        f"- **Codebase Gate:** `{cm['zero_error_status']}` ({cm['total_lines_of_code']} LOC / {cm['total_verified_functions']} verified functions)",
        "",
        "## 1. Active Network & Mesh Ports",
        "| Service | Bind Address | Port | Role |",
        "| :--- | :--- | :--- | :--- |",
        "| `git_bash_mcp.py` | `127.0.0.1` | `8310` | Local MCP SSE & JSON-RPC Tool Server |",
        "| `mesh_3d.py` | `127.0.0.1` | `8320` | 3D WebGL Earth/Satellite/Code-Transfer HUD & Control API |",
        "| `mesh_3d.py` (Mirror) | `0.0.0.0` | `8321` | Read-Only LAN/Tailscale Telemetry & Proof Relay |",
        "| `carbon-node` | `127.0.0.1` | `8091` | Carbon Core Compute Node |",
        "| `astra-ws-hub` | `127.0.0.1` | `8088` | Astra WebSocket Telemetry Hub |",
        "| `alstra-core` | `127.0.0.1` | `8090` | Alstra AI Core & Bidirectional Webhook |",
        "| `neon-node` | `127.0.0.1` | `8109` | Neon Mesh Node |",
        "| `hydrogen-node` | `127.0.0.1` | `8111` | Hydrogen Spine Node |",
        "| `mavlink-udp` | `127.0.0.1` | `14550` | MAVLink v2 Flying Car Swarm Telemetry UDP |",
        "",
        "## 2. 3D WebGL Spatial Layers (`8320` HUD)",
        "- **Earth Sphere:** NASA GIBS `BlueMarble_NextGeneration` textured globe + 10° graticule + Greensboro LOS beam.",
        "- **Zero-Trust Hexagonal Shield:** Dynamic geodesic dome (`R = 1.54`) driven by CISA KEV & RF Guard posture.",
        "- **Polar Aurora Rings:** Live NOAA Planetary `Kp` index geomagnetic storm rings at `65°N / 65°S`.",
        "- **Orbital Satellite Ring:** CelesTrak NORAD GP catalogs (Starlink, GPS, Galileo, GLONASS, BeiDou, Weather) + live ISS.",
        "- **Flying Car Swarm:** 3-UAV VTOL wireframe vehicles hovering above Greensboro with `CAR_POV` cockpit chase cam.",
        "- **3D Self-Correcting Code Mesh:** Diamond ring of Qwen 2.5 7B, Llama 3.1 8B, DeepSeek-R1, and Gemini 2.5 with animated AST-verified code packets.",
        "- **Giant Alstra Cage:** Outer geodesic super-mesh (`R = 6.4`) + BFT Quorum pulsing core ring.",
        "",
        f"## 3. Registered MCP Tools ({len(mcp_tools)} Active)",
        "| Tool | Purpose |",
        "| :--- | :--- |",
    ]
    for t in mcp_tools:
        lines.append(f"| `{t['name']}` | {t['doc']} |")

    lines.extend([
        "",
        f"## 4. Verified Python Modules ({len(cm['module_breakdown'])} Modules)",
        "| Module | Lines | Functions | Classes | SHA-256 (12) |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for m in cm["module_breakdown"]:
        lines.append(f"| `{m.get('file', 'unknown')}` | {m.get('lines', 0)} | {m.get('functions', 0)} | {m.get('classes', 0)} | `{m.get('sha12', 'n/a')}` |")

    ARCH_MD.write_text("\n".join(lines) + "\n")
    return {"ok": True, "path": str(ARCH_MD), "modules": len(cm["module_breakdown"]), "mcp_tools": len(mcp_tools)}

if __name__ == "__main__":
    print(json.dumps(generate_architecture_md(), indent=2))
