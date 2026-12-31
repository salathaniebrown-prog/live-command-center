import json, os, socket, time
from pathlib import Path
from ed25519_signer import sign_payload
from log_rotator import tail_last_line
from telemetry_spine import sync_email

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
REPORT_OUT = BASE / "morning_digest_report.json"

def _scan_active_ports(start_p: int = 8080, end_p: int = 8360) -> list:
    open_ports = []
    for port in range(start_p, end_p + 1):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.05):
                open_ports.append(port)
        except Exception:
            pass
    return open_ports

def sync_port_map() -> dict:
    state_p = BASE / "mesh_state.json"
    nodes = json.loads(state_p.read_text()) if state_p.exists() else {}
    live_ports = _scan_active_ports(8080, 8360)
    mapped = {int(v["port"]) for v in nodes.values()}

    unmapped = sorted(p for p in live_ports if p not in mapped)
    for target, p in zip(("carbon-node", "neon-node", "hydrogen-node"), unmapped):
        if target in nodes:
            nodes[target]["port"] = p

    state_p.write_text(json.dumps(nodes, indent=2) + "\n")
    return {"live_ports_scanned": live_ports, "updated_nodes": {k: nodes[k] for k in ("carbon-node", "astra-ws-hub", "alstra-core", "neon-node", "hydrogen-node") if k in nodes}}

def generate_morning_report(send_email: bool = False) -> dict:
    port_sync = sync_port_map()
    auto_p = BASE / "autopilot_overnight.json"
    omni_p = BASE / "omni_skill_artifact.json"
    quorum_p = BASE / "byzantine_quorum_proof.json"

    auto_data = json.loads(auto_p.read_text(errors="ignore")) if auto_p.exists() else {}
    omni_data = json.loads(omni_p.read_text(errors="ignore")) if omni_p.exists() else {}
    quorum_data = json.loads(quorum_p.read_text(errors="ignore")) if quorum_p.exists() else {}

    mesh_tail = tail_last_line(BASE / "mesh_telemetry_ledger.jsonl")
    sat_tail = tail_last_line(BASE / "sat_proof_ledger.jsonl")

    report = {
        "schema": "GIT-BASH-MORNING-DIGEST-V1",
        "generated_local": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "epoch": int(time.time()),
        "autopilot_cycles": auto_data.get("cycle", 0),
        "five_node_stack": auto_data.get("stack", {}),
        "port_auto_discovery": port_sync,
        "ledger_tails": {
            "mesh_seq": mesh_tail.get("seq", 0),
            "sat_seq": sat_tail.get("seq", 0),
        },
        "bft_quorum": {
            "reached": quorum_data.get("quorum_reached", False),
            "votes": f"{quorum_data.get('yes_votes', 0)}/{quorum_data.get('total_voters', 0)}",
        },
        "omni_artifact_sha16": omni_data.get("artifact_sha256", "")[:16],
    }
    report.update(sign_payload(report))
    REPORT_OUT.write_text(json.dumps(report, indent=2) + "\n")

    if send_email:
        snap_p = BASE / "mesh_snapshot.json"
        manifest = json.loads(snap_p.read_text(errors="ignore")).get("manifest", {}) if snap_p.exists() else {}
        manifest["morning_digest"] = {k: v for k, v in report.items() if k != "public_key_pem"}
        report["email_sync"] = sync_email(manifest, os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))

    return report

if __name__ == "__main__":
    print(json.dumps(generate_morning_report(send_email=False), indent=2))
