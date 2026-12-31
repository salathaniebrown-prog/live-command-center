import os

def _alstra_html_ui():
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if os.path.exists(p) else b"<h1>HUD MISSING</h1>"
import json, os, socket, subprocess, threading, time, urllib.request

# === ALSTRA VISION TELEMETRY STATE ===
import time as _vtime
VISION_TELEMETRY = {
    "active": False,
    "fps": 0,
    "latency_ms": 0,
    "detections": [],
    "last_update": 0
}

from pathlib import Path

STATE_FILE = Path.home() / "live-command-center" / "state" / "command_center_pc.json"
DEFAULT_PORTS = [
    {"id": "p-8088", "name": "ALSTRA CORE", "host": "127.0.0.1", "port": 8088, "path": "/api/health", "expect": "ok"},
    {"id": "p-8090", "name": "ASTRA NEXUS", "host": "127.0.0.1", "port": 8090, "path": "/api/status", "expect": "ok"},
    {"id": "p-8152", "name": "PC HUD", "host": "127.0.0.1", "port": 8152, "path": "/api/status", "expect": "ONLINE"},
    {"id": "p-8220", "name": "MESH ALPHA", "host": "127.0.0.1", "port": 8220, "path": "/api/status", "expect": "ok"},
    {"id": "p-8240", "name": "MESH BETA", "host": "127.0.0.1", "port": 8240, "path": "/api/status", "expect": "ok"},
    {"id": "p-8766", "name": "EAGLE EYES", "host": "127.0.0.1", "port": 8766, "path": "/api/status", "expect": "ok"}
]

DEFAULT_WF = [
    {"id": "wf-1", "name": "Start Alstra & Astra Core", "cmd": "for f in ~/astra-enterprise-core/*alstra*.py ~/live-command-center/*astra*.py; do [ -f \"$f\" ] && nohup python3 \"$f\" >/dev/null 2>&1 & done; sleep 1; pgrep -fa python3 | head -n 4", "status": "READY", "last_run": "NEVER", "output": "Standing by"},
    {"id": "wf-2", "name": "Restart Mesh Nodes (8220/8240)", "cmd": "pkill -f 'mesh_bridge|8220|8240' 2>/dev/null || true; for f in ~/astra-enterprise-core/*mesh*.py ~/live-command-center/*mesh*.py; do [ -f \"$f\" ] && nohup python3 \"$f\" >/dev/null 2>&1 & done; echo 'Mesh cycle triggered'", "status": "READY", "last_run": "NEVER", "output": "Standing by"},
    {"id": "wf-3", "name": "HTTP Health Sweep", "cmd": "for p in 8088 8090 8152 8220 8240 8766; do code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 1 127.0.0.1:$p/api/status); echo \":$p -> HTTP $code\"; done", "status": "READY", "last_run": "NEVER", "output": "Standing by"},
    {"id": "wf-4", "name": "Mirror Ledger & State Spine", "cmd": "mkdir -p ~/astra-enterprise-core/state && cp -f ~/live-command-center/state/*.json ~/astra-enterprise-core/state/ 2>/dev/null && echo 'State synced'", "status": "READY", "last_run": "NEVER", "output": "Standing by"},
    {"id": "wf-5", "name": "Stop Non-HUD Workers", "cmd": "pgrep -fa python3 | grep -v pc_server.py | awk '{print $1}' | xargs -r kill 2>/dev/null; echo 'Auxiliary workers stopped'", "status": "READY", "last_run": "NEVER", "output": "Standing by"},
    {"id": "wf-6", "name": "Storage & RAM Guard", "cmd": "df -h ~ | tail -n 1 && awk '/MemAvailable/ {printf \"Avail RAM: %.1f MB\\n\", $2/1024}' /proc/meminfo", "status": "READY", "last_run": "NEVER", "output": "Standing by"}
]

DEFAULT_THRESHOLDS = {"max_load": 4.0, "max_mem": 85.0, "min_nodes": 1, "max_temp": 75.0, "notify": True, "auto_heal": True}
LOCK = threading.Lock()

def load_state():
    if STATE_FILE.exists():
        try:
            d = json.loads(STATE_FILE.read_text("utf-8"))
            if "workflows" in d:
                d.setdefault("ports", list(DEFAULT_PORTS))
                d.setdefault("thresholds", dict(DEFAULT_THRESHOLDS))
                return d
        except Exception: pass
    return {"workflows": DEFAULT_WF, "ports": list(DEFAULT_PORTS), "thresholds": dict(DEFAULT_THRESHOLDS), "events": [], "telemetry": [], "boots": 0}

def save_state(s):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2), "utf-8")
    os.replace(tmp, STATE_FILE)

STATE = load_state()
with LOCK:
    STATE["boots"] = STATE.get("boots", 0) + 1
    STATE["events"].insert(0, "[" + time.strftime("%H:%M:%S") + "] Full telemetry + auto-heal HUD online")
    STATE["events"] = STATE["events"][:25]
    save_state(STATE)

def probe_nodes():
    with LOCK:
        plist = list(STATE.get("ports", DEFAULT_PORTS))
    out = []
    for item in plist:
        t0, ok, ms, http_code = time.monotonic(), False, -1, 0
        host = item.get("host", "127.0.0.1")
        port = int(item.get("port", 0))
        path = item.get("path", "").strip()
        expect = item.get("expect", "").strip()
        if path:
            if not path.startswith("/"): path = "/" + path
            url = "http" + "://" + host + ":" + str(port) + path
            try:
                req = urllib.request.Request(url, method="GET")
                with urllib.request.urlopen(req, timeout=0.35) as resp:
                    http_code = resp.getcode()
                    body = resp.read(512).decode("utf-8", "ignore")
                    ms = round((time.monotonic() - t0) * 1000, 1)
                    ok = (200 <= http_code < 400) and (not expect or expect in body)
            except Exception as e:
                http_code = getattr(e, "code", 0)
        else:
            try:
                with socket.create_connection((host, port), timeout=0.15):
                    ok = True
                    ms = round((time.monotonic() - t0) * 1000, 1)
            except Exception: pass
        out.append({"id": item["id"], "name": item["name"], "host": host, "port": port, "path": path, "http": http_code, "online": ok, "ms": ms})
    return out

def get_metrics():
    load = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.0
    mem_pct = 0.0
    try:
        vals = {}
        for line in open("/proc/meminfo", "r", encoding="utf-8"):
            if ":" in line:
                k, v = line.split(":", 1)
                vals[k] = int(v.strip().split()[0])
        tot, av = vals.get("MemTotal", 0), vals.get("MemAvailable", 0)
        if tot > 0: mem_pct = round(((tot - av) / tot) * 100, 1)
    except Exception: pass
    nodes = probe_nodes()
    on_cnt = sum(1 for n in nodes if n["online"])
    pt = {"t": time.strftime("%H:%M:%S"), "load": load, "mem": mem_pct, "nodes": on_cnt}
    with LOCK:
        hist = STATE.setdefault("telemetry", [])
        hist.append(pt)
        STATE["telemetry"] = hist[-40:]
        save_state(STATE)
        tel_copy = list(STATE["telemetry"])
    return {"load": load, "mem": mem_pct, "nodes": nodes, "on": on_cnt, "telemetry": tel_copy}

def run_cmd(cmd):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        txt = (p.stdout or p.stderr or "Done (exit 0)").strip()
        return p.returncode, txt[:400]
    except Exception as e:
        return 1, str(e)[:400]

def run_wf(wf_id):
    with LOCK:
        w = next((x for x in STATE["workflows"] if x["id"] == wf_id), None)
        if not w: return {"ok": False}
        cmd, name = w["cmd"], w["name"]
    code, out = run_cmd(cmd)
    st, now = ("PASS" if code == 0 else "EXIT " + str(code)), time.strftime("%H:%M:%S")
    with LOCK:
        for x in STATE["workflows"]:
            if x["id"] == wf_id: x["status"], x["last_run"], x["output"] = st, now, out
        STATE["events"].insert(0, "[" + now + "] " + name + " -> " + st)
        STATE["events"] = STATE["events"][:25]
        save_state(STATE)
    return {"ok": True}

def trigger_android_alert(msg):
    safe = msg.replace('"', "'")[:140]
    pass # SILENCED: pass # SILENCED: subprocess.Popen("command -v termux-vibrate >/dev/null && termux-vibrate -d 300; command -v termux-notification >/dev/null && termux-notification -t 'ASTRA HUD ALERT' -c \"" + safe + "\" --id astra-hud", shell=True)

def check_alerts(load, mem_pct, on_cnt):
    do_heal = False
    with LOCK:
        th = STATE.setdefault("thresholds", dict(DEFAULT_THRESHOLDS))
        alerts = []
        if load > float(th.get("max_load", 4.0)): alerts.append("HIGH LOAD: " + str(load))
        if mem_pct > float(th.get("max_mem", 85.0)): alerts.append("HIGH RAM: " + str(mem_pct) + "%")
        if on_cnt < int(th.get("min_nodes", 1)): alerts.append("LOW NODES: " + str(on_cnt))
        cur_t = get_silicon_telemetry().get("peak_temp_c", 0.0)
        if cur_t > float(th.get("max_temp", 75.0)): alerts.append("HIGH TEMP: " + str(cur_t) + "C")
        prev = STATE.get("active_alerts", [])
        if alerts and alerts != prev:
            joined = " | ".join(alerts)
            STATE["events"].insert(0, "[" + time.strftime("%H:%M:%S") + "] ALERT: " + joined)
            STATE["events"] = STATE["events"][:25]
            if th.get("notify", True): trigger_android_alert(joined)
            if th.get("auto_heal", True) and on_cnt < int(th.get("min_nodes", 1)): do_heal = True
        STATE["active_alerts"] = alerts
        save_state(STATE)
    if do_heal:
        threading.Thread(target=run_wf, args=("wf-1",), daemon=True).start()
    return alerts, dict(th)

def export_snapshot():
    snap_dir = Path.home() / "live-command-center" / "state" / "snapshots"
    mirror_dir = Path.home() / "astra-enterprise-core" / "state" / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    mirror_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    m = get_metrics()
    with LOCK:
        payload = {
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "metrics": {"load": m["load"], "mem_pct": m["mem"], "online_nodes": m["on"], "total_nodes": len(m["nodes"])},
            "nodes": m["nodes"],
            "telemetry_history": list(STATE.get("telemetry", [])),
            "thresholds": dict(STATE.get("thresholds", DEFAULT_THRESHOLDS)),
            "recent_events": list(STATE.get("events", []))[:25]
        }
        STATE["events"].insert(0, "[" + time.strftime("%H:%M:%S") + "] SNAPSHOT SAVED: snap_" + ts + ".json")
        STATE["events"] = STATE["events"][:25]
        save_state(STATE)
    fname = "snap_" + ts + ".json"
    raw = json.dumps(payload, indent=2)
    (snap_dir / fname).write_text(raw, "utf-8")
    (mirror_dir / fname).write_text(raw, "utf-8")
    return fname, payload

SNAP_INTERVAL_MIN = 30

def _auto_snapshot_loop():
    while True:
        time.sleep(SNAP_INTERVAL_MIN * 60)
        try:
            export_snapshot()
            for folder in ("live-command-center", "astra-enterprise-core"):
                d = Path.home() / folder / "state" / "snapshots"
                files = sorted(d.glob("snap_*.json"))
                for old in files[:-48]:
                    old.unlink(missing_ok=True)
        except Exception:
            pass

threading.Thread(target=_auto_snapshot_loop, daemon=True).start()

import hashlib

def get_forensic_audit():
    procs = []
    try:
        out = subprocess.check_output("ps -eo pid,pcpu,rss,etimes,args 2>/dev/null || ps -ef", shell=True, text=True)
        for line in out.splitlines()[1:]:
            if "python" in line or "alstra" in line or "astra" in line:
                parts = line.split(None, 4)
                if len(parts) >= 5 and parts[0].isdigit():
                    procs.append({
                        "pid": int(parts[0]),
                        "cpu_pct": float(parts[1]),
                        "rss_mb": round(int(parts[2]) / 1024, 1),
                        "uptime_sec": int(parts[3]),
                        "cmd": parts[4][:110]
                    })
    except Exception:
        pass

    hashes = {}
    for rel in ("live-command-center/pc_core.py", "live-command-center/pc_server.py", "live-command-center/state/command_center_pc.json"):
        fp = Path.home() / rel
        if fp.exists():
            hashes[fp.name] = hashlib.sha256(fp.read_bytes()).hexdigest()[:16]

    return {
        "worker_count": len(procs),
        "total_worker_ram_mb": round(sum(p["rss_mb"] for p in procs), 1),
        "workers": procs[:12],
        "silicon": get_silicon_telemetry(),
        "integrity_sha256": hashes
    }

def export_snapshot():
    snap_dir = Path.home() / "live-command-center" / "state" / "snapshots"
    mirror_dir = Path.home() / "astra-enterprise-core" / "state" / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    mirror_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    m = get_metrics()
    forensic = get_forensic_audit()
    with LOCK:
        payload = {
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "metrics": {"load": m["load"], "mem_pct": m["mem"], "online_nodes": m["on"], "total_nodes": len(m["nodes"])},
            "forensic_model_audit": forensic,
            "nodes": m["nodes"],
            "telemetry_history": list(STATE.get("telemetry", [])),
            "thresholds": dict(STATE.get("thresholds", DEFAULT_THRESHOLDS)),
            "recent_events": list(STATE.get("events", []))[:25]
        }
        STATE["events"].insert(0, "[" + time.strftime("%H:%M:%S") + "] FORENSIC SNAP: snap_" + ts + ".json (" + str(forensic["worker_count"]) + " workers, " + str(forensic["total_worker_ram_mb"]) + "MB)")
        STATE["events"] = STATE["events"][:25]
        save_state(STATE)
    fname = "snap_" + ts + ".json"
    raw = json.dumps(payload, indent=2)
    (snap_dir / fname).write_text(raw, "utf-8")
    (mirror_dir / fname).write_text(raw, "utf-8")
    return fname, payload

def _dynamic_snap_worker():
    last_ts = time.monotonic()
    while True:
        time.sleep(15)
        with LOCK:
            mins = int(STATE.get("snap_interval_min", 30))
        if mins <= 0:
            last_ts = time.monotonic()
            continue
        if (time.monotonic() - last_ts) >= (mins * 60):
            last_ts = time.monotonic()
            try:
                export_snapshot()
                for folder in ("live-command-center", "astra-enterprise-core"):
                    d = Path.home() / folder / "state" / "snapshots"
                    for old in sorted(d.glob("snap_*.json"))[:-48]:
                        old.unlink(missing_ok=True)
            except Exception:
                pass

threading.Thread(target=_dynamic_snap_worker, daemon=True).start()

import glob

def get_silicon_telemetry():
    temps = []
    for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*"))[:16]:
        try:
            t_raw = int(Path(z, "temp").read_text().strip())
            c = round(t_raw / 1000.0, 1) if t_raw > 1000 else round(float(t_raw), 1)
            if 15.0 <= c <= 125.0:
                name = Path(z, "type").read_text().strip() if Path(z, "type").exists() else os.path.basename(z)
                temps.append((name, c))
        except Exception:
            pass
    peak_temp = max((t[1] for t in temps), default=0.0)
    peak_zone = next((t[0] for t in temps if t[1] == peak_temp), "N/A")

    gpu_mhz, gpu_busy = "N/A", "N/A"
    try:
        g_clk = Path("/sys/class/kgsl/kgsl-3d0/gpuclk")
        if g_clk.exists(): gpu_mhz = str(round(int(g_clk.read_text().strip()) / 1000000)) + "MHz"
        g_bsy = Path("/sys/class/kgsl/kgsl-3d0/gpubusy")
        if g_bsy.exists():
            a, b = [int(x) for x in g_bsy.read_text().strip().split()]
            if b > 0: gpu_busy = str(round((a / b) * 100, 1)) + "%"
    except Exception:
        pass

    cpu_mhz = "N/A"
    freqs = []
    for f in glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq"):
        try: freqs.append(int(Path(f).read_text().strip()) // 1000)
        except Exception: pass
    if freqs: cpu_mhz = str(max(freqs)) + "MHz"

    return {"peak_temp_c": peak_temp, "peak_zone": peak_zone, "gpu_clk": gpu_mhz, "gpu_busy": gpu_busy, "cpu_max_mhz": cpu_mhz}
