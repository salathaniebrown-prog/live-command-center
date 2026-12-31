import json
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
CFG_FILE = BASE / "mcp_client_config.json"

def generate_client_config() -> dict:
    host = "127.0.0.1"
    cfg = {
        "mcpServers": {
            "git-bash-mesh": {
                "transport": "sse",
                "url": f"http://{host}:8310/sse",
                "command": "python",
                "args": [str((BASE / "git_bash_mcp.py").resolve())],
                "tools": [
                    "local_git_status",
                    "run_local_bash",
                    "mesh_node_health",
                    "self_audit_codebase",
                    "auto_fix_code_endings",
                    "set_3d_orbit_camera",
                    "run_hyper_solar_pulse",
                    "run_satellite_proof",
                    "verify_ed25519_proof",
                ],
            }
        }
    }
    CFG_FILE.write_text(json.dumps(cfg, indent=2) + "\n")
    return cfg

if __name__ == "__main__":
    print(json.dumps(generate_client_config(), indent=2))
