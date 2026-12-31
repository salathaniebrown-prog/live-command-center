#!/data/data/com.termux/files/usr/bin/python3
import json, pathlib, subprocess, sys, time

REPO = pathlib.Path.home() / "projects/GIT-BASH"
GRAF = REPO / "grafana"
sys.path.insert(0, str(REPO / "mcp-servers"))
import fw1_osiris_engine, pqc_telemetry_context

def render(show_all=False):
    fw = fw1_osiris_engine.get_fw1_osiris_frame()
    pq = pqc_telemetry_context.build_crypto_context()
    rh = json.loads((GRAF / "ram_heal_state.json").read_text()) if (GRAF / "ram_heal_state.json").exists() else {}
    reg = json.loads((GRAF / "cluster_nodes_registry.json").read_text()) if (GRAF / "cluster_nodes_registry.json").exists() else {"nodes": {}}
    ps = subprocess.check_output(["ps", "aux"], text=True)
    p11 = fw.get("ports_11", {})
    up_cnt = sum(1 for v in p11.values() if v.get("up"))
    ram = rh.get("ram", {})
    dms = [("WD","edge_watchdog_daemon.py"),("5D","htop_5d_autocoder.py"),("RAM","ram_endpoint_healer.py"),("PQC","pqc_gradient_engine.py"),("30N","cluster_30node_sync.py"),("CF","cloudflared")]
    print("=" * 64)
    print(f" ASTRA v505 MATRIX // GSO-NODE-01 | PORTS: {up_cnt}/11 UP")
    print(f" FREE RAM: {ram.get('free_mb','N/A')}MB | " + " ".join(f"{k}:{'UP' if v in ps else 'DN'}" for k,v in dms))
    print(f" PQC: {pq.get('kem_suite')} | E:{pq.get('kem_epoch_30s')} | M:{pq.get('merkle_root','')[:16]}...")
    print("-" * 64)
    cells = [f":{pt}[{'UP '+str(i['rtt_ms'])+'ms' if i.get('up') else 'DN'}]" for pt, i in p11.items()]
    for idx in range(0, len(cells), 3):
        print(" " + "  ".join(f"{c:<19}" for c in cells[idx:idx+3]))
    nodes = reg.get("nodes", {})
    print("-" * 64)
    print(f" 30-NODE CLUSTER CHECK-INS: {len(nodes)}/30 ACTIVE")
    if show_all:
        now = time.time()
        for nid, ni in list(nodes.items())[:30]:
            print(f"  -> {nid:<20} {ni.get('ip',''):<14} {ni.get('free_mb',0)}MB L:{ni.get('load1',0)} ({round(now-float(ni.get('ts',now)),1)}s)")
    print("=" * 64)

if __name__ == "__main__":
    render("--all" in sys.argv)
