import hashlib, json, os, time
from pathlib import Path
from vm_index import WRITE_Q

HOME = Path.home()
PRIMARY = HOME / "projects/GIT-BASH/mcp-servers"
MIRRORS = [
    HOME / "astra-enterprise-core/mcp-servers",
    HOME / "alstra-workspace/live-command-center/mcp-servers",
    HOME / "mesh3d_live/live-command-center/mcp-servers",
]
WATCH_FILES = ("server.py", "start.sh", "vm_index.py", "vm_exec.py", "vm_telemetry.py", "vm_frontier.py", "vm_dcim.py", "vm_substation.py", "vm_bim.py", "vm_twin_cx.py", "vm_peering_mep.py", "vm_tandem.py", "vm_infinite.py", "vm_guard.py", "vm_ui.html")

def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]

def scan_listening_ports():
    local_only, exposed = [], []
    for proc_net in ("/proc/net/tcp", "/proc/net/tcp6"):
        p = Path(proc_net)
        if not p.exists():
            continue
        for line in p.read_text().splitlines()[1:]:
            cols = line.split()
            if len(cols) < 4 or cols[3] != "0A":
                continue
            addr_hex, port_hex = cols[1].split(":")
            port = int(port_hex, 16)
            is_loopback = addr_hex in ("0100007F", "00000000000000000000000001000000", "0000000000000000FFFF00000100007F")
            (local_only if is_loopback else exposed).append(port)
    return sorted(set(local_only)), sorted(set(exposed))

def run_host_guard(auto_heal=True):
    local_ports, exposed_ports = scan_listening_ports()
    drift, healed = [], []
    hashes = {}

    for fn in WATCH_FILES:
        src = PRIMARY / fn
        if not src.exists():
            continue
        s_hash = _sha(src)
        hashes[fn] = s_hash
        for mdir in MIRRORS:
            mdir.mkdir(parents=True, exist_ok=True)
            dst = mdir / fn
            if not dst.exists() or _sha(dst) != s_hash:
                drift.append(f"{mdir.parent.name}/{fn}")
                if auto_heal:
                    if dst.exists():
                        dst.unlink()
                    os.link(src, dst)
                    healed.append(f"{mdir.parent.name}/{fn}")

    seal = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    res = {
        "ok": True,
        "status": "SECURE_LOCALHOST" if not exposed_ports else "WARN_EXPOSED_PORT",
        "pid": os.getpid(),
        "local_ports": local_ports,
        "exposed_ports": exposed_ports,
        "mirror_seal": seal,
        "drift_detected": len(drift),
        "auto_healed": healed
    }
    WRITE_Q.put((time.time(), 8355, "guard.audit", json.dumps(res)[:256]))
    return res
