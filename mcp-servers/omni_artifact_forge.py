import hashlib, json, time
from pathlib import Path
from coding_core import audit_codebase
from ed25519_signer import sign_payload
from ground_station_pass import compute_greensboro_los
from drone_flock_swarm import step_ai_drone_swarm
from stack_doctor import run_full_doctor

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
OMNI_FILE = BASE / "omni_skill_artifact.json"

def forge_omni_artifact() -> dict:
    now = int(time.time())
    snap_p = BASE / "mesh_snapshot.json"
    sat_p = BASE / "sat_proof_pulse.json"
    sol_p = BASE / "hyper_solar_pulse.json"
    alstra_p = Path.home() / "alstra-workspace/alstra_council_outbox.json"

    snap = json.loads(snap_p.read_text(errors="ignore")) if snap_p.exists() else {}
    sat = json.loads(sat_p.read_text(errors="ignore")) if sat_p.exists() else {}
    sol = json.loads(sol_p.read_text(errors="ignore")) if sol_p.exists() else {}
    alstra = json.loads(alstra_p.read_text(errors="ignore")) if alstra_p.exists() else {}

    los = compute_greensboro_los()
    drones = step_ai_drone_swarm()
    doctor = run_full_doctor()
    audit = audit_codebase()

    ghi = float(sol.get("ghi_wm2", 0.0))
    avg_bat = round(sum(d["battery_pct"] for d in drones["drones"]) / max(1, len(drones["drones"])), 1)
    solar_assist_min = round((ghi / 1000.0) * 18.5, 1)

    skill_domains = {
        "01_spatial_webgl_3d": {
            "port": 8320,
            "mirror_port": 8321,
            "tracked_json_nodes": len(snap.get("jsons", {})),
            "nasa_gibs_bytes": doctor["nasa_gibs_texture"]["bytes"],
        },
        "02_orbital_astrophysics": {
            "total_satellites": sat.get("total_tracked_satellites", 0),
            "iss_elevation_deg": los.get("elevation_deg", -90.0),
            "iss_slant_km": los.get("slant_range_km", 0.0),
            "next_passes_24h": len(los.get("next_passes_24h", [])),
        },
        "03_autonomous_uav_swarm": {
            "active_uavs": drones["active_uavs"],
            "mode": drones["mode"],
            "avg_battery_pct": avg_bat,
            "faa_ceiling_compliant": drones["faa_ceiling_ok"],
        },
        "04_solar_thermodynamics": {
            "ghi_wm2": ghi,
            "pv_yield_kw_per_kwp": sol.get("pv_yield_kw_per_kwp", 0.0),
            "cell_temp_c": sol.get("cell_temp_c", 0.0),
        },
        "05_alstra_quad_ai_council": {
            "models": ["Qwen2.5-7B", "Llama-3.1-8B", "DeepSeek-R1-Distill", "Gemini-2.5-Flash"],
            "outbox_active": bool(alstra),
            "bridge": alstra.get("bridge", "READY"),
        },
        "06_cryptographic_provenance": {
            "backend": doctor["crypto_abi"]["active_backend"],
            "ed25519_fingerprint": doctor["crypto_abi"]["fingerprint"],
            "sat_merkle_root": sat.get("merkle_root_sha256", "")[:16],
        },
        "07_self_healing_ast_core": {
            "healthy_modules": audit["healthy_modules"],
            "doctor_status": doctor["status"],
        },
    }

    cross_synthesis = {
        "solar_to_uav_endurance_bonus_min": solar_assist_min,
        "orbital_relay_ready": bool(los.get("visible") and drones["active_uavs"] >= 3),
        "unified_skill_count": len(skill_domains),
    }

    artifact = {
        "schema": "GIT-BASH-OMNI-SKILL-ARTIFACT-V1",
        "epoch": now,
        "hub": "Greensboro-NC (36.0726N,-79.7920W)",
        "cross_synthesis": cross_synthesis,
        "domains": skill_domains,
    }
    raw = json.dumps(artifact, sort_keys=True).encode("utf-8")
    artifact["artifact_sha256"] = hashlib.sha256(raw).hexdigest()
    artifact.update(sign_payload(artifact))
    OMNI_FILE.write_text(json.dumps(artifact, indent=2) + "\n")
    return artifact

if __name__ == "__main__":
    print(json.dumps(forge_omni_artifact(), indent=2))
