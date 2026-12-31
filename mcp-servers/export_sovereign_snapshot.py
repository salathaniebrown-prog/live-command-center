import json, subprocess, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH"
TELEM = BASE / "telemetry"
TELEM.mkdir(parents=True, exist_ok=True)

def _git_head(repo: Path):
    if not (repo / ".git").exists():
        return "uninitialized"
    try:
        return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"

def generate_sovereign_snapshot():
    ts = int(time.time())
    repos = {
        "GIT-BASH": _git_head(BASE),
        "astra-enterprise-core": _git_head(Path.home() / "astra-enterprise-core"),
        "live-command-center": _git_head(Path.home() / "live-command-center"),
    }
    modules = [
        "vm_vsan_truenas.py (20-Node vSAN, 1000GHz CPU, TrueNAS SCALE, Immersion, 140mm Fans, Thermal Failover)",
        "spine_leaf_vxc.py (8x32 Full-Mesh Clos Spine-Leaf 102.4Tbps, L2 Carrier-Neutral VXCs)",
        "opennebula_orchestrator.py (OpenNebula 6.10 LTS, Sunstone :9869, OneGate, OneFlow, H100 VFIO, XML-RPC :2633)",
        "proxmox_ve_fabric.py (Proxmox VE KVM/LXC, Native ZFS + Ceph HCI, Isolated Multi-Tenant Pools)",
        "crypto_gitbash_platform.py (Crypto // Git-Bash Sovereign Platform — Salathaniel S A Brown Sr)"
    ]
    scripts = [
        "install_opennebula_ubuntu.sh",
        "setup_proxmox_ceph_cluster.sh",
        "deploy_hybrid_cloud.sh"
    ]
    manifest = {
        "ok": True,
        "timestamp": ts,
        "platform": "CRYPTO // GIT-BASH SOVEREIGN PLATFORM",
        "operator": "Salathaniel S A Brown Sr",
        "location": "DC-ALPHA (Greensboro-West) <-> DC-BETA (Piedmont-East)",
        "ports": [8311, 8355, 8088, 8501],
        "repositories": repos,
        "active_modules": modules,
        "deployment_scripts": scripts,
        "3d_visualization": [
            "DC-Alpha/DC-Beta Building Shell & Overhead Chiller Ducts",
            "64-Rack Instanced Perimeter + 20-Node vSAN + TrueNAS + Dielectric Immersion",
            "Animated CFD Hot/Cold Aisle Airflow Streams",
            "8x32 Spine-Leaf Clos Mesh + Carrier VXC Trunks",
            "Proxmox HQ/Edge Towers + OpenNebula H100 GPU Pods",
            "Live WebXR & Side-by-Side (SBS) Stereo VR Stream (:8355/api/vr_stream)",
            "Click-to-Inspect 3D Raycasting HUD"
        ]
    }

    json_out = TELEM / "SOVEREIGN_PLATFORM_SNAPSHOT.json"
    md_out = TELEM / "SOVEREIGN_PLATFORM_SNAPSHOT.md"
    json_out.write_text(json.dumps(manifest, indent=2))

    md_lines = [
        f"# CRYPTO // GIT-BASH SOVEREIGN PLATFORM SNAPSHOT",
        f"- **Operator**: Salathaniel S A Brown Sr",
        f"- **Timestamp**: {ts}",
        f"- **Facility**: {manifest['location']}",
        f"- **Active Ports**: `{manifest['ports']}`",
        "",
        "## Synchronized Repositories",
        *[f"- `{k}`: `{v}`" for k, v in repos.items()],
        "",
        "## Active Backend Modules",
        *[f"- {m}" for m in modules],
        "",
        "## Bare-Metal Deployment Scripts",
        *[f"- `mcp-servers/{s}`" for s in scripts],
        "",
        "## 3D Spatial & VR Capabilities",
        *[f"- {v}" for v in manifest["3d_visualization"]],
    ]
    md_out.write_text("\n".join(md_lines) + "\n")
    manifest["json_path"] = str(json_out)
    manifest["md_path"] = str(md_out)
    return manifest

def handle_snapshot_rpc(method: str, params: dict):
    if method in ("snapshot.export", "snapshot.status"):
        return generate_sovereign_snapshot()
    return None
