import json, os, time
from aos_autoencoder_v143 import get_aos_backhaul_telemetry
from cluster_orch_v151 import fanout_cluster
from vault_ledger_v147 import verify_chain

BASE = os.path.expanduser("~/projects/GIT-BASH")
REPORT_DIR = os.path.join(BASE, "reports")
os.makedirs(REPORT_DIR, exist_ok=True)

def generate_audit_report():
    ts = int(time.time())
    iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
    aos = get_aos_backhaul_telemetry(force_rca=False)
    cluster = fanout_cluster()
    vault = verify_chain()
    ae = aos.get("autoencoder", {})

    md_lines = [
        f"# ASTRA SPATIAL CORE // AUDIT & INCIDENT REPORT ({iso})",
        "",
        "## 1. CCSDS AOS 10G Ethernet Backhaul & Unsupervised Autoencoder",
        f"- **Protocol**: {aos.get('protocol')}",
        f"- **Throughput**: {aos.get('backhaul_gbps')} Gbps ({aos.get('cadu_frames_sec')} CADU/s, VC Util: {aos.get('vc_utilization_pct')}%)",
        f"- **Autoencoder Loss / Sigma**: `loss={ae.get('loss')}` | `sigma={ae.get('anomaly_sigma')}σ` (Steps: `{ae.get('steps')}`)",
        f"- **RCA Engine**: `{aos.get('rca_engine')}` — {aos.get('rca_report')}",
        "",
        "## 2. Cryptographic SHA-256 Vault Ledger",
        f"- **Chain Integrity**: `{'VALID' if vault.get('valid') else 'ALERT'}`",
        f"- **Total Sealed Blocks**: `{vault.get('total_blocks')}`",
        f"- **Head Hash**: `{vault.get('head_hash')}`",
        "",
        "## 3. Multi-Node Cluster Mesh RTT Matrix",
        f"- **Cluster Online**: `{cluster.get('cluster_online')}`"
    ]
    for nd in cluster.get("nodes", []):
        md_lines.append(f"- **{nd.get('node')}** (`{nd.get('url')}`): `{nd.get('state')}` | RTT `{nd.get('rtt_ms')}ms` | Role: `{nd.get('role')}`")

    fname = f"astra_audit_{ts}.md"
    fpath = os.path.join(REPORT_DIR, fname)
    with open(fpath, "w") as f:
        f.write("\n".join(md_lines) + "\n")

    files = sorted(os.listdir(REPORT_DIR))
    for old in files[:-25]:
        try:
            os.remove(os.path.join(REPORT_DIR, old))
        except Exception:
            pass

    return dict(
        version="v158",
        report_file=fpath,
        filename=fname,
        vault_valid=vault.get("valid"),
        vault_blocks=vault.get("total_blocks"),
        cluster_online=cluster.get("cluster_online"),
        sigma=ae.get("anomaly_sigma")
    )
