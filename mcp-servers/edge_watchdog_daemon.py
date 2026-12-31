#!/data/data/com.termux/files/usr/bin/python3
import os, socket, subprocess, time, pathlib, shutil

REPO = pathlib.Path.home() / "projects/GIT-BASH"
TMP = pathlib.Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "tmp"
TMP.mkdir(parents=True, exist_ok=True)

SERVICES = [
    (8321, "mesh_3d_8321_host.py"),
    (8355, "chronicles_v13_8355.py"),
    (8325, "hypermesh_8325.py"),
    (8310, "git_bash_mcp.py"),
    (8080, "astra_omni_mux.py"),
]

def is_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.6)
        return s.connect_ex(("127.0.0.1", port)) == 0

def find_script(name):
    for p in REPO.rglob(name):
        return str(p)
    for p in pathlib.Path.home().glob(f"*/{name}"):
        return str(p)
    return None

def vocal_alert(msg):
    tts = shutil.which("termux-tts-speak")
    if tts:
        subprocess.Popen([tts, "-r", "1.15", msg], start_new_session=True)

def heal_services():
    for port, script in SERVICES:
        if not is_open(port):
            target = find_script(script)
            if target:
                logf = open(TMP / f"astra_{port}.log", "a")
                subprocess.Popen(["python3", target], stdout=logf, stderr=logf, start_new_session=True)
                print(f"[HEAL] :{port} -> {target}", flush=True); vocal_alert(f"Astra mesh healed port {port}")

def ensure_cloudflared():
    cf = shutil.which("cloudflared")
    if not cf:
        return
    out = subprocess.check_output(["ps", "aux"], text=True)
    if "[c]loudflared" not in out and "cloudflared tunnel" not in out:
        edge_port = 8080 if is_open(8080) else 8355
        logf = open(TMP / "cloudflared_edge.log", "a")
        subprocess.Popen(
            [cf, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{edge_port}"],
            stdout=logf, stderr=logf, start_new_session=True
        )
        print(f"[EDGE] cloudflared tunnel opened -> http://localhost:{edge_port}", flush=True)

def ensure_autocoder():
    out = subprocess.check_output(["ps", "aux"], text=True)
    if "htop_5d_autocoder.py" not in out:
        target = find_script("htop_5d_autocoder.py")
        if target:
            logf = open(TMP / "astra_htop5d.log", "a")
            subprocess.Popen(["python3", target], stdout=logf, stderr=logf, start_new_session=True)
            print("[AUTO-5D] Launched htop_5d_autocoder.py", flush=True)

LAST_SNAP = 0.0

def ensure_local_snapshot():
    global LAST_SNAP
    if time.time() - LAST_SNAP >= 1800:
        sh = REPO / "astra_wal_archive.sh"
        if sh.exists():
            subprocess.Popen(["bash", str(sh)], start_new_session=True)
            LAST_SNAP = time.time()
            print("[SNAP] Triggered scheduled local WAL & Grafana archive", flush=True)

def cap_log_sizes(max_bytes=5242880):
    for lf in TMP.glob("*.log"):
        try:
            if lf.stat().st_size > max_bytes:
                data = lf.read_bytes()[-1048576:]
                lf.write_bytes(data)
                print(f"[LOG-CAP] Trimmed {lf.name} to 1MB tail", flush=True)
        except Exception:
            pass

def ensure_ram_healer():
    out = subprocess.check_output(["ps", "aux"], text=True)
    if "ram_endpoint_healer.py" not in out:
        target = find_script("ram_endpoint_healer.py")
        if target:
            logf = open(TMP / "astra_ram_heal.log", "a")
            subprocess.Popen(["python3", target], stdout=logf, stderr=logf, start_new_session=True)
            print("[RAM-HEAL] Launched ram_endpoint_healer.py", flush=True)

def ensure_pqc_gradient():
    out = subprocess.check_output(["ps", "aux"], text=True)
    if "pqc_gradient_engine.py" not in out:
        target = find_script("pqc_gradient_engine.py")
        if target:
            logf = open(TMP / "astra_pqc_gd.log", "a")
            subprocess.Popen(["python3", target], stdout=logf, stderr=logf, start_new_session=True)
            print("[PQC-GD] Launched pqc_gradient_engine.py", flush=True)

if __name__ == "__main__":
    while True:
        heal_services()
        ensure_cloudflared()
        ensure_autocoder()
        ensure_pqc_gradient()
        ensure_ram_healer()
        ensure_local_snapshot()
        cap_log_sizes()
        time.sleep(5)


# --- ASTRA v508 15s RAM COMPACTION & 30-NODE TELEMETRY DAEMON ---
import threading as _v508_th, time as _v508_tm
def _v508_loop():
    while True:
        try:
            import v509_rpc_dock_reaper
            v509_rpc_dock_reaper.sweep_and_sync()
            import v511_proc; v511_proc.sample()
            import v519_lean_supervisor; v519_lean_supervisor.sweep_lean()
            import v532_port_binder; v532_port_binder.bind_all_ports()
            import v533_forensic_sync; v533_forensic_sync.sync_forensic_manifest()
            import v540_facility_patch; v540_facility_patch.sync_facility()
            import v543_telco_cloud, v538_crossfeed; v543_telco_cloud.sync_telco_cloud()
            import v544_hyperscale_dc; v544_hyperscale_dc.sync_hyperscale(); v538_crossfeed.synthesize_5d()
            import subprocess as _sp
            if b"v535_5port_generators.py" not in _sp.check_output(["ps", "aux"]):
                _sp.Popen(["python3", str(Path.home() / "projects" / "GIT-BASH" / "mcp-servers" / "v535_5port_generators.py"), "--daemon"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)

            import v530_spine_recover; v530_spine_recover.recover_and_spine()
            import v528_vault_rotator; v528_vault_rotator.capture_with_astatus(False)
        except Exception:
            pass
        _v508_tm.sleep(15)
_v508_th.Thread(target=_v508_loop, daemon=True).start()
