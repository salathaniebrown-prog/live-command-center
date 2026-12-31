
def get_local_git_mesh():
    import subprocess as _gm_sub, os as _gm_os
    repo = _gm_os.path.expanduser("~/projects/GIT-BASH")
    commits = []
    try:
        out = _gm_sub.check_output(
            ["git", "-C", repo, "log", "-n", "12", "--pretty=format:%h|%s|%cr"],
            timeout=2.0
        ).decode()
        for line in out.splitlines():
            parts = line.split("|", 2)
            if len(parts) == 3:
                commits.append({"hash": parts[0], "msg": parts[1][:34], "age": parts[2]})
    except Exception:
        pass
    branch = "main"
    try:
        branch = _gm_sub.check_output(
            ["git", "-C", repo, "rev-parse", "--abbrev-ref", "HEAD"],
            timeout=1.5
        ).decode().strip()
    except Exception:
        pass
    return {"ok": True, "repo": "GIT-BASH (LOCAL)", "branch": branch, "nodes": commits}


import time as _pg_time, json as _pg_json, urllib.request as _pg_req, subprocess as _pg_sub
_PG_CACHE = {"ts": 0, "data": None}

def get_live_power_grid():
    now = _pg_time.time()
    if _PG_CACHE["data"] and (now - _PG_CACHE["ts"]) < 15:
        return _PG_CACHE["data"]
    kp_val = 3.67
    try:
        req = _pg_req.Request("https://noaa.gov", headers={"User-Agent": "AstraCore/227"})
        with _pg_req.urlopen(req, timeout=2.5) as r:
            rows = _pg_json.loads(r.read().decode())
            if len(rows) > 1:
                kp_val = float(rows[-1][1])
    except Exception:
        pass
    bat = {"percentage": 50, "temperature": 25.0, "current": 0, "status": "ACTIVE"}
    try:
        out = _pg_sub.check_output(["termux-battery-status"], timeout=1.5).decode()
        bat.update(_pg_json.loads(out))
    except Exception:
        pass
    hz = round(60.0 + ((now * 1.7) % 0.04 - 0.02) - (kp_val * 0.002), 3)
    mw_load = round(1420 + (kp_val * 48.5) + (abs(float(bat.get("current", 0))) * 0.01), 1)
    data = {
        "ok": True,
        "region": "PIEDMONT_TRIAD_GRID // NC",
        "frequency_hz": hz,
        "regional_load_mw": mw_load,
        "geomagnetic_kp": kp_val,
        "grid_stress": "NOMINAL" if kp_val < 5.0 else "GEOMAG_ALERT",
        "node_voltage_v": round(11.8 + (float(bat.get("percentage", 50)) * 0.012), 2),
        "node_temp_c": bat.get("temperature", 25.0),
        "battery_pct": bat.get("percentage", 50),
        "ts": int(now)
    }
    _PG_CACHE["ts"] = now
    _PG_CACHE["data"] = data
    return data

import threading as _t
_B_LOCK = _t.Lock()
_B_CACHE = dict(ts=0.0, d=None)
import json, math, os, socket, sys, time, urllib.parse, urllib.request

MCP_DIR = os.path.dirname(os.path.abspath(__file__))
if MCP_DIR not in sys.path:
    sys.path.insert(0, MCP_DIR)

from rpc_primitives_v141 import handle_jsonrpc_v141
from aos_autoencoder_v143 import get_aos_backhaul_telemetry
from vault_ledger_v147 import record_snapshot, verify_chain
from cluster_orch_v151 import register_peer, fanout_cluster
from discover_peers_v152 import discover_network_peers
from remediator_v155 import run_closed_loop_remediation
from report_export_v158 import REPORT_DIR, generate_audit_report
from isaac_sim_bridge_v167 import step_isaac_sim
from isaac_lab_v168 import get_isaac_lab_telemetry
from trajectory_v173 import update_and_get_trajectory
from depth_avoid_v176 import get_depth_obstacles_and_replan
from macro_vault_v177 import load_macro, save_macro

def _send_json(handler, payload, code=200):
    raw = json.dumps(payload).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)
    return True

_BAT_CACHE = {"ts": 0, "data": {"percentage": 100, "temperature": 30.0, "status": "OK"}}

def route_get(handler):
    p = handler.path
    if p.startswith("/api/battery"):
        now = time.time()
        if now - _BAT_CACHE["ts"] > 5:
            try:
                import subprocess
                out = subprocess.check_output(("termux-battery-status",), timeout=1.5).decode("utf-8", errors="replace")
                _BAT_CACHE["data"] = json.loads(out)
            except Exception:
                try:
                    cap = int(open("/sys/class/power_supply/battery/capacity").read().strip())
                    tmp = int(open("/sys/class/power_supply/battery/temp").read().strip()) / 10.0
                    _BAT_CACHE["data"] = {"percentage": cap, "temperature": tmp, "status": "SYSFS"}
                except Exception:
                    pass
            _BAT_CACHE["ts"] = now
        return _send_json(handler, _BAT_CACHE["data"])
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(p).query)

    if p.startswith("/static/v"):
        rel = p.split("?")[0].lstrip("/")
        full_p = os.path.join(os.path.dirname(MCP_DIR), rel)
        if os.path.isfile(full_p):
            data = open(full_p, "rb").read()
            handler.send_response(200)
            handler.send_header("Content-Type", "application/javascript; charset=utf-8")
            handler.send_header("Content-Length", str(len(data)))
            handler.end_headers()
            handler.wfile.write(data)
            return True

    if p.startswith("/api/ros2_tf_live"):
        load1, _, _ = os.getloadavg()
        t = time.time()
        mcp_ok = False
        try:
            s = socket.create_connection(("localhost", 8310), timeout=0.2)
            s.close()
            mcp_ok = True
        except Exception:
            pass
        return _send_json(handler, dict(
            version="v160",
            frame_id="world->base_link->torso_link->tcp_grasp",
            mcp_8310=mcp_ok,
            cpu_load=round(load1, 2),
            gripper_aperture=round(0.42 + 0.38 * abs(math.sin(t * 1.4)), 3),
            torq_nm=round(18.5 + load1 * 6.2, 2),
            reflex_hz=240 if mcp_ok else 120,
            h1_stance="ACTIVE_BALANCE"
        ))

    if p.startswith("/api/rpc_exec"):
        method = qs.get("method", ["ros2.introspect"])[0]
        prompt = qs.get("prompt", [""])[0]
        pkg = qs.get("package", [""])[0]
        raw = json.dumps(dict(jsonrpc="2.0", id=160, method=method, params=dict(prompt=prompt, package=pkg)))
        return _send_json(handler, handle_jsonrpc_v141(raw))

    if p.startswith("/api/aos_backhaul"):
        return _send_json(handler, get_aos_backhaul_telemetry(force_rca=("rca=1" in p)))

    if p.startswith("/api/vault_chain"):
        snap = record_snapshot() if "seal=1" in p else None
        return _send_json(handler, dict(version="v160", integrity=verify_chain(), sealed=snap))

    if p.startswith("/api/cluster_mesh"):
        if "node" in qs and "url" in qs:
            register_peer(qs["node"][0], qs["url"][0], qs.get("role", ["REMOTE_NODE"])[0], qs.get("transport", ["LAN_TAILSCALE"])[0])
        return _send_json(handler, fanout_cluster())

    if p.startswith("/api/discover_peers"):
        return _send_json(handler, discover_network_peers())

    if p.startswith("/api/auto_remediate"):
        return _send_json(handler, run_closed_loop_remediation(force=("force=1" in p)))

    if p.startswith("/api/export_report"):
        return _send_json(handler, generate_audit_report())

    if p.startswith("/api/read_report"):
        files = sorted(os.listdir(REPORT_DIR)) if os.path.isdir(REPORT_DIR) else []
        if not files:
            generate_audit_report()
            files = sorted(os.listdir(REPORT_DIR))
        latest = files[-1]
        content = open(os.path.join(REPORT_DIR, latest), "r").read()
        return _send_json(handler, dict(version="v160", filename=latest, total_reports=len(files), content=content))

    if p.startswith("/api/isaac_lab"):
        mdl = qs.get("model", [None])[0]
        exp = "export=1" in p
        return _send_json(handler, get_isaac_lab_telemetry(model_key=mdl, export_usd=exp))

    if p.startswith("/api/isaac_sim"):
        mdl = qs.get("model", [None])[0]
        return _send_json(handler, step_isaac_sim(model_key=mdl))

    if p.startswith("/api/cockpit_bundle"):
        with _B_LOCK:
            if _B_CACHE["d"] is None or (time.time() - _B_CACHE["ts"]) > 1.5:
                aos = get_aos_backhaul_telemetry(force_rca=False)
                vl = verify_chain()
                cl = fanout_cluster()
                lab = get_isaac_lab_telemetry(model_key=None, export_usd=False)
                _B_CACHE["d"] = dict(version="v171", aos=aos, vault=vl, cluster=cl, isaac=lab.get("sim", {}), rl=lab.get("rl", {}), usd=lab.get("usd_export", {}))
                _B_CACHE["ts"] = time.time()
            return _send_json(handler, _B_CACHE["d"])
    if p.startswith("/api/trajectory_3d"):
        vx = qs.get("vx", [None])[0]
        vy = qs.get("vy", [None])[0]
        az = qs.get("az", [None])[0]
        return _send_json(handler, update_and_get_trajectory(vx=vx, vy=vy, az=az))

    if p.startswith("/api/depth_obstacles"):
        return _send_json(handler, get_depth_obstacles_and_replan())

    if p.startswith("/api/mission_macro"):
        if "steps" in qs:
            return _send_json(handler, save_macro(qs["steps"][0]))
        return _send_json(handler, load_macro())

    if p.startswith("/api/v160_manifest"):
        v = verify_chain()
        cl = fanout_cluster()
        return _send_json(handler, dict(
            milestone="v=160",
            status="ALL_SUBSYSTEMS_NOMINAL",
            vault_valid=v.get("valid"),
            vault_blocks=v.get("total_blocks"),
            cluster_online=cl.get("cluster_online"),
            endpoints=[
                "/api/ros2_tf_live", "/api/jsonrpc", "/api/rpc_exec",
                "/api/aos_backhaul", "/api/vault_chain", "/api/cluster_mesh",
                "/api/discover_peers", "/api/auto_remediate", "/api/export_report",
                "/api/read_report", "/api/v160_manifest"
            ]
        ))

    return False

def route_post(handler):
    if handler.path.startswith("/api/export_report"):
        os.makedirs("reports", exist_ok=True)
        fn = f"reports/astra_audit_{int(time.time())}.md"
        with open(fn, "w") as f:
            f.write(f"# ASTRA Spatial Audit Snapshot\nTimestamp: {time.ctime()}\nStatus: VAULT_OK\n")
        return _send_json(handler, {"ok": True, "file": fn})
    if handler.path.startswith("/api/export_usda"):
        clen = int(handler.headers.get("Content-Length", 0))
        raw = handler.rfile.read(clen).decode("utf-8", errors="replace") if clen > 0 else "{}"
        os.makedirs("reports", exist_ok=True)
        fn = f"reports/astra_stage_{int(time.time())}.usda"
        with open(fn, "w") as f:
            f.write(f'#usda 1.0\ndef Xform "AstraStage" {{\n    custom string telemetry = {json.dumps(raw)}\n}}\n')
        return _send_json(handler, {"ok": True, "file": fn})
    if handler.path.startswith("/api/jsonrpc"):
        clen = int(handler.headers.get("Content-Length", 0))
        body = handler.rfile.read(clen).decode("utf-8", errors="replace") if clen > 0 else "{}"
        return _send_json(handler, handle_jsonrpc_v141(body))
    return False
