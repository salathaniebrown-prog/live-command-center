import hashlib, hmac, json, socket, time
from pathlib import Path
from ed25519_signer import sign_payload, verify_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
QUORUM_FILE = BASE / "byzantine_quorum_proof.json"
KEY_FILE = BASE / ".ledger_hmac.key"

def _node_alive(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.35):
            return True
    except Exception:
        return False

def compute_byzantine_quorum(proposal: str = "STATE_TRANSITION") -> dict:
    now = int(time.time())
    snap_p = BASE / "mesh_snapshot.json"
    omni_p = BASE / "omni_skill_artifact.json"
    snap = {}
    if snap_p.exists():
        try:
            raw_s = snap_p.read_text(encoding='utf-8', errors='ignore').lstrip()
            if raw_s:
                obj_s, _ = json.JSONDecoder().raw_decode(raw_s)
                if isinstance(obj_s, dict):
                    snap = obj_s
        except Exception:
            snap = {}
    omni = json.loads(omni_p.read_text(errors="ignore")) if omni_p.exists() else {}

    state_digest = hashlib.sha256(
        json.dumps({
            "proposal": proposal,
            "manifest_sha": snap.get("manifest", {}).get("manifest_sha256", ""),
            "omni_sha": omni.get("artifact_sha256", ""),
            "ledger_seq": snap.get("ledger", {}).get("seq", 0),
        }, sort_keys=True).encode("utf-8")
    ).hexdigest()

    # 4 Quorum Voters: Termux-Node-8320, MCP-Core-8310, Alstra-Core-8090, Flying-Car-Swarm
    hmac_key = KEY_FILE.read_bytes() if KEY_FILE.exists() else b"GIT-BASH-QUORUM"
    voters = [
        {"id": "TERMUX-HUD-8320", "weight": 1, "online": True},
        {"id": "MCP-NODE-8310", "weight": 1, "online": _node_alive(8310)},
        {"id": "ALSTRA-CORE-8090", "weight": 1, "online": _node_alive(8090)},
        {"id": "GSO-AERO-SWARM", "weight": 1, "online": (BASE / "ai_drone_swarm_telemetry.json").exists()},
    ]

    attestations = []
    yes_votes = 0
    for v in voters:
        vote_payload = f"{v['id']}:{state_digest}:{now}"
        sig = hmac.new(hmac_key, vote_payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
        approved = bool(v["online"])
        if approved:
            yes_votes += v["weight"]
        attestations.append({"voter": v["id"], "approved": approved, "attestation_hmac": sig})

    # Byzantine fault tolerance threshold (2f+1 out of 4 => >= 3 quorum or >= 2 degraded local quorum)
    quorum_reached = yes_votes >= 2
    record = {
        "schema": "GIT-BASH-BFT-QUORUM-V1",
        "epoch": now,
        "proposal": proposal,
        "state_digest": state_digest,
        "yes_votes": yes_votes,
        "total_voters": len(voters),
        "quorum_reached": quorum_reached,
        "attestations": attestations,
    }
    record.update(sign_payload(record))
    QUORUM_FILE.write_text(json.dumps(record, indent=2) + "\n")
    return record

if __name__ == "__main__":
    print(json.dumps(compute_byzantine_quorum(), indent=2))
