import json, os, socket, subprocess, time
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
MATRIX_OUT = BASE / "five_node_health_matrix.json"

TARGET_NODES = [
    {"key": "carbon", "id": "carbon-node", "default_port": 8330, "role": "Carbon Core"},
    {"key": "astra", "id": "astra-ws-hub", "default_port": 8088, "role": "Astra Telemetry"},
    {"key": "alstra", "id": "alstra-core", "default_port": 8090, "role": "Alstra Engine"},
    {"key": "neon", "id": "neon-node", "default_port": 8331, "role": "Neon Mesh"},
    {"key": "hydrogen", "id": "hydrogen-node", "default_port": 8332, "role": "Hydrogen Spine"},
]

def _probe_port(host: str, port: int) -> tuple[bool, float]:
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True, round((time.perf_counter() - t0) * 1000.0, 2)
    except Exception:
        return False, 0.0

def _proc_metrics(keyword: str) -> dict:
    # Inspect matching local processes via /proc or ps for CPU% and RSS MB
    cpu_pct = 0.0
    rss_mb = 0.0
    pids = []
    res = subprocess.run(["ps", "-eo", "pid,pcpu,rss,args"], capture_output=True, text=True)
    if res.returncode == 0:
        for line in res.stdout.splitlines()[1:]:
            parts = line.split(None, 3)
            if len(parts) < 4:
                continue
            pid_s, cpu_s, rss_s, cmd = parts
            if keyword in cmd.lower() and "overnight_autopilot" not in cmd and "node_health_matrix" not in cmd:
                pids.append(int(pid_s))
                cpu_pct += float(cpu_s)
                rss_mb += int(rss_s) / 1024.0
    return {"pids": pids, "proc_count": len(pids), "cpu_pct": round(cpu_pct, 2), "rss_mb": round(rss_mb, 2)}

def build_health_matrix() -> dict:
    state_p = BASE / "mesh_state.json"
    reg = json.loads(state_p.read_text(errors="ignore")) if state_p.exists() else {}
    auto_p = BASE / "autopilot_overnight.json"
    auto = json.loads(auto_p.read_text(errors="ignore")) if auto_p.exists() else {}
    sys_load = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.0

    rows = []
    online_count = 0
    for spec in TARGET_NODES:
        cfg = reg.get(spec["id"], {})
        host = cfg.get("host", "127.0.0.1")
        port = int(cfg.get("port", spec["default_port"]))
        port_up, latency_ms = _probe_port(host, port)
        pm = _proc_metrics(spec["key"])
        alive = port_up or pm["proc_count"] > 0
        if alive:
            online_count += 1
        rows.append({
            "node": spec["key"].upper(),
            "id": spec["id"],
            "role": spec["role"],
            "endpoint": f"{host}:{port}",
            "heartbeat": "ONLINE" if port_up else ("PROC_ACTIVE" if pm["proc_count"] > 0 else "STANDBY"),
            "port_open": port_up,
            "latency_ms": latency_ms,
            "cpu_pct": pm["cpu_pct"],
            "rss_mb": pm["rss_mb"],
            "pids": pm["pids"],
        })

    matrix = {
        "schema": "GIT-BASH-5NODE-HEALTH-MATRIX-V1",
        "epoch": int(time.time()),
        "local_time": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "host_load_1m": sys_load,
        "autopilot_cycle": auto.get("cycle", 0),
        "active_nodes": f"{online_count}/{len(rows)}",
        "matrix": rows,
    }
    matrix.update(sign_payload(matrix))
    MATRIX_OUT.write_text(json.dumps(matrix, indent=2) + "\n")
    return matrix

if __name__ == "__main__":
    print(json.dumps(build_health_matrix(), indent=2))
