import json, os, subprocess, sys
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
REPO = Path.home() / "projects/GIT-BASH"
GI = REPO / ".gitignore"

RUNTIME_IGNORES = [
    "mcp-servers/sat_proof_pulse.json",
    "mcp-servers/omni_skill_artifact.json",
    "mcp-servers/ai_drone_swarm_telemetry.json",
    "mcp-servers/greensboro_24h_passes.json",
    "mcp-servers/alstra_council_last.json",
    "mcp-servers/earth_texture_meta.json",
    "mcp-servers/flock_camera_sync.json",
    "mcp-servers/mcp_client_config.json",
]

gi_txt = GI.read_text(errors="ignore") if GI.exists() else ""
for item in RUNTIME_IGNORES:
    if item not in gi_txt:
        gi_txt = gi_txt.rstrip() + "\n" + item + "\n"
GI.write_text(gi_txt)

# Purge any bloated or corrupt runtime JSON files (>512KB or invalid JSON)
purged = []
for jf in BASE.glob("*.json"):
    if jf.name == "mesh_state.json":
        continue
    try:
        if jf.stat().st_size > 524288:
            jf.unlink()
            purged.append(jf.name)
            continue
        json.loads(jf.read_text(errors="ignore"))
    except Exception:
        jf.unlink(missing_ok=True)
        purged.append(jf.name)

# Re-hydrate fresh live telemetry & omni-artifact
for sh in ("hyper_solar_telemetry.sh", "satellite_telemetry.sh"):
    sp = BASE / sh
    if sp.exists():
        subprocess.run(["bash", str(sp)], capture_output=True, timeout=20)

sys.path.insert(0, str(BASE))
from log_rotator import sweep_ledgers
from omni_artifact_forge import forge_omni_artifact

rotated = sweep_ledgers()
omni = forge_omni_artifact()

print(json.dumps({
    "vacuum_ok": True,
    "purged_bloated_jsons": purged,
    "ledger_rotation": rotated,
    "omni_domains_fused": omni["cross_synthesis"]["unified_skill_count"],
    "artifact_sha256": omni["artifact_sha256"][:16],
}, indent=2))
