import ctypes, gc, json, os, py_compile, socket, subprocess, time
from pathlib import Path

HOME = Path.home()
REPO = HOME / "projects" / "GIT-BASH"
STAT = REPO / "static"
SEARCH_DIRS = (REPO / "mcp-servers", HOME / "ALSTRA_VERIFIED_EVIDENCE_BUNDLE", HOME / "astra-enterprise-core", HOME)

PORT_MAP = (
    (8080, "server.py"),
    (8090, "alstra_unified_8090_gateway.py"),
    (8095, "alstra_master_spine_8095.py"),
    (8099, "alstra_genius_brain_8099.py"),
    (8119, "agentic_mesh_8119.py"),
    (8134, "astra_circuit_breaker_8134.py"),
    (8145, "astra_autonomous_agent_8145.py"),
    (8153, "astra_alstra_dual_persona_8153.py"),
    (8155, "astra_cognitive_rf_mitosis_8155.py"),
    (8310, "git_bash_mcp.py"),
    (8321, "mesh_3d_8321_host.py"),
    (8325, "hypermesh_8325.py"),
    (8330, "8330"),
    (8335, "8335"),
    (8340, "8340"),
    (8350, "8350"),
    (8355, "8355"),
)

def ram_pct():
    mem = dict()
    for ln in Path("/proc/meminfo").read_text().splitlines():
        k, v = ln.split(":", 1)
        mem[k.strip()] = int(v.strip().split()[0])
    return round((1.0 - mem.get("MemAvailable", 0) / max(1, mem.get("MemTotal", 1))) * 100.0, 1)

def locate_script(hint):
    for d in SEARCH_DIRS:
        if not d.exists():
            continue
        direct = d / hint
        if direct.exists():
            return direct
        for p in sorted(d.glob("*.py")):
            if hint in p.name and "v5" not in p.name:
                return p
    return None

def bind_all_ports():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    used = ram_pct()
    rows = list()
    up_cnt = 0
    for port, hint in PORT_MAP:
        ok = False
        try:
            with socket.create_connection(("localhost", port), timeout=0.12):
                ok = True
        except Exception:
            pass
        sc = locate_script(hint)
        action = "BOUND" if ok else "UNBOUND"
        if not ok and sc and used < 80.0:
            subprocess.Popen(["python3", str(sc)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.2)
            try:
                with socket.create_connection(("localhost", port), timeout=0.15):
                    ok = True
                    action = "STARTED"
            except Exception:
                action = "SPAWNED"
            used = ram_pct()
        elif not ok and used >= 80.0:
            action = "RAM_GATED"
        if ok:
            up_cnt += 1
        rows.append({
            "port": port, "target": hint,
            "script": sc.name if sc else "MISSING",
            "up": ok, "status": action
        })
    log = subprocess.check_output(["git", "-C", str(REPO), "log", "-n", "6", "--oneline"], text=True).splitlines()
    out = {"ts": time.time(), "ram_pct": used, "up": up_cnt, "total": len(PORT_MAP), "ports": rows, "commits": log}
    (STAT / "v532_port_matrix.json").write_text(json.dumps(out))
    return out

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    r = bind_all_ports()
    print(f"V532_BOUND // PORTS={r['up']}/{r['total']} // RAM={r['ram_pct']}%")
