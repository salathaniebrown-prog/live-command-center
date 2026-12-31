#!/data/data/com.termux/files/usr/bin/bash
B="$HOME/projects/GIT-BASH"
T="${PREFIX:-/data/data/com.termux/files/usr}/tmp"
termux-wake-lock 2>/dev/null || true

up() {
  curl -fsS --max-time 1 "http://localhost:$1/health" >/dev/null 2>&1 || \
    "$B/mcp-servers/safe_relaunch.sh" "$B/$2" "$3" "$T/$4" >/dev/null 2>&1
}

up 8364 "mcp-servers/v664_discovery_mesh.py" "[v]664_discovery_mesh.py" "v664_discovery.log"
up 8372 "mcp-servers/crypto_datalab_8372.py" "[c]rypto_datalab_8372.py" "crypto_datalab_8372.log"
up 8321 "mcp-servers/mesh_3d_8321_host.py" "[m]esh_3d_8321_host.py" "mesh_3d_8321.log"
up 8345 "mcp-servers/dc_beta_8345.py" "[d]c_beta_8345.py" "dc_beta_8345.log"
up 8315 "mcp-servers/gemini_connector_8315.py" "[g]emini_connector_8315.py" "gemini_connector_8315.log"
up 8090 "mcp-servers/v683_edge_relays.py" "[v]683_edge_relays.py" "v683_edge_relays.log"
echo "ASTRA_FOREVER_STACK_ONLINE -> :8321 | :8364 | :8372 | :8345 | :8315"
