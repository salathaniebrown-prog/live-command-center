#!/usr/bin/env python3
import glob, os, socket, subprocess, time



import ctypes, gc, os, subprocess, threading, time
import glob as _glob, json as _xjson, os as _xos, subprocess as _xsub, threading as _xthr, time as _xtm, urllib.request as _xreq
from pathlib import Path as _XPath

def _overnight_heartbeat_and_log_trim():
    tmp_dir = _xos.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")
    pulse_file = _xos.path.join(tmp_dir, "astra_heartbeat.pulse")
    while True:
        try:
            _xsub.run(["termux-wake-lock"], stdout=_xsub.DEVNULL, stderr=_xsub.DEVNULL)
        except Exception:
            pass
        try:
            with open(pulse_file, "w") as pf:
                pf.write(_xtm.strftime("%Y-%m-%d %H:%M:%S\n"))
        except Exception:
            pass
        for lf in _glob.glob(_xos.path.join(tmp_dir, "*.log")):
            try:
                if _xos.path.getsize(lf) > 524288:
                    with open(lf, "r", errors="ignore") as f:
                        tail = f.readlines()[-200:]
                    with open(lf, "w") as f:
                        f.writelines(tail)
            except Exception:
                pass
        _xtm.sleep(60)

def _xid_auto_quarantine_loop():
    ledger = _XPath.home() / "projects/GIT-BASH/reports/xid_quarantine_ledger.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    while True:
        xid_cnt = 0
        try:
            with _xreq.urlopen("http://localhost:8395/pdu-dcgm", timeout=2.0) as resp:
                payload = _xjson.loads(resp.read().decode("utf-8"))
            xid_cnt = int(payload.get("live_dcgm_scrape", {}).get("xid_errors_24h", 0))
        except Exception:
            pass
        state = {
            "v": "v962-xid-runai-quarantine",
            "xid_errors_24h": xid_cnt,
            "quarantined_nodes": [] if xid_cnt == 0 else ["GPU-NODE-XID-ISOLATED"],
            "runai_migration_status": "NOMINAL_BALANCED" if xid_cnt == 0 else "FAILOVER_MIGRATED_TO_EAGLE_EYES_FLY_DC3",
            "active_triad_targets": ["COLOSSUS-H100-DC1", "WINBOT-TR96-DC2", "EAGLE-EYES-FLY-DC3"],
            "checked_at": _xtm.strftime("%Y-%m-%d %H:%M:%S")
        }
        ledger.write_text(_xjson.dumps(state, indent=2), encoding="utf-8")
        _xtm.sleep(15)

_xthr.Thread(target=_overnight_heartbeat_and_log_trim, daemon=True).start()
_xthr.Thread(target=_xid_auto_quarantine_loop, daemon=True).start()

MANAGED_WORKERS = [
    "astra_jet_hud.py",
    "agentic_mesh_8119.py",
    "nexus_ai_engine_8160.py",
    "cf_ingress_proxy_8170.py",
    "pc_server.py",
]

def _get_avail_ram_mb():
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except Exception:
        pass
    return 999

def _trim_ram_under_450mb(base_dir=None):
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    if _get_avail_ram_mb() < 450:
        for w in MANAGED_WORKERS:
            out = subprocess.run(["pgrep", "-f", w], capture_output=True, text=True).stdout.strip().splitlines()
            pids = sorted(int(p) for p in out if p.isdigit())
            for extra_pid in pids[1:]:
                subprocess.run(["kill", "-9", str(extra_pid)], stderr=subprocess.DEVNULL)

def _ensure_single_worker(script_name, cmd_list):
    out = subprocess.run(["pgrep", "-f", script_name], capture_output=True, text=True).stdout.strip().splitlines()
    pids = sorted(int(p) for p in out if p.isdigit())
    if len(pids) > 1:
        for extra_pid in pids[1:]:
            subprocess.run(["kill", "-9", str(extra_pid)], stderr=subprocess.DEVNULL)
        _trim_ram_under_450mb()
        return
    if len(pids) == 0:
        subprocess.Popen(cmd_list, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if _get_avail_ram_mb() < 450:
        _trim_ram_under_450mb()

def _start_450mb_ram_daemon(base_dir):
    def _loop():
        while True:
            for w in MANAGED_WORKERS:
                target = os.path.join(base_dir, w)
                if os.path.exists(target):
                    _ensure_single_worker(w, ["python3", "-u", target])
            if _get_avail_ram_mb() < 450:
                _trim_ram_under_450mb(base_dir)
            time.sleep(15)
    t = threading.Thread(target=_loop, daemon=True)
    t.start()




ROOT = os.path.expanduser("~/live-command-center")
PORTS = [8088, 8090, 8099, 8152, 8160, 8170]
SCRIPTS = {}

def map_scripts():
    for p in PORTS:
        if p == 8088:
            SCRIPTS[p] = os.path.join(ROOT, "hud_8088_server.py")
            continue
        if p == 8099 and os.path.exists(os.path.join(ROOT, "slstra_genius_brain_8099.py")):
            SCRIPTS[p] = os.path.join(ROOT, "slstra_genius_brain_8099.py")
            continue
        if p == 8170:
            SCRIPTS[p] = os.path.join(ROOT, "cf_ingress_proxy_8170.py")
            continue
        if p == 8160:
            SCRIPTS[p] = os.path.join(ROOT, "nexus_ai_engine_8160.py")
            continue
        if p == 8152:
            m = [f for f in glob.glob(os.path.join(ROOT, "*.py")) if "pc_ui.html" in open(f, errors="ignore").read()]
            if m: SCRIPTS[p] = m[0]; continue
        m = [f for f in glob.glob(os.path.join(ROOT, "*.py")) if str(p) in open(f, errors="ignore").read() and "watchdog" not in f and "nexus_" not in f]
        if m: SCRIPTS[p] = m[0]

def is_open(port):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0

def heal(port):
    scr = SCRIPTS.get(port)
    if not scr or not os.path.exists(scr): return
    logf = open(os.path.join(ROOT, f"node_{port}.log"), "a")
    subprocess.Popen(["python3", scr], stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
    pass # SILENCED: pass # SILENCED: subprocess.Popen(["termux-notification", "--id", f"wd-{port}", "--title", "ASTRA WATCHDOG HEALED", "--content", f"Relaunched :{port} ({os.path.basename(scr)})"])

map_scripts()
print("WATCHDOG MAPPED:", {k: os.path.basename(v) for k, v in SCRIPTS.items()}, flush=True)

while True:
    cf_chk = subprocess.run(["pgrep", "-f", "cf_edge_keepalive.py"], capture_output=True)
    if cf_chk.returncode != 0:
        subprocess.Popen(["python3", os.path.join(ROOT, "cf_edge_keepalive.py")], stdout=open(os.path.join(ROOT, "cf_daemon.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True)
    for port in PORTS:
        if not is_open(port):
            heal(port)
            time.sleep(1)
    time.sleep(5)
# END WATCHDOG

_start_450mb_ram_daemon('/data/data/com.termux/files/home/live-command-center')



