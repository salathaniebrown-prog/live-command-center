import v682_cutover_and_hourly as v682
import json, os, socket, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
sys.path.insert(0, os.path.join(BASE_DIR, "mcp-servers"))

import v668_catalog_usda as v668
import v675_auto_healer as v675_heal
import v679_mesh_ops as v679
import v680_physical_twin_engine as v680

PORT = 8364
PREFIX = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
RELAUNCH_SH = os.path.join(BASE_DIR, "mcp-servers", "safe_relaunch.sh")
STATE_FILE = os.path.join(PREFIX, "tmp", "v664_discovery_state.json")

MATRIX = [
    (8088, "ASTRA-INGRESS"), (8090, "ARCTIC-SAT-CORE"), (8099, "TELEMETRY-RELAY"),
    (8100, "MCP-BRIDGE"), (8310, "GIT-BASH-MCP"), (8321, "DC-ALPHA-3D-COCKPIT"),
    (8325, "HYPERMESH-ORBITAL"), (8330, "DC-ALPHA-177B-CORE"), (8335, "NEURAL-SYNC"),
    (8340, "OPTICAL-DWDM"), (8345, "DC-BETA-PIEDMONT-TWIN"), (8350, "MISSION-BUS-SUB"),
    (8355, "CHRONICLES-V13-HUD"), (8364, "V664-DISCOVERY-MESH"), (8370, "CRYPTO-DATALAB-NODE"),
    (11434, "OLLAMA-LOCAL-LLM"),
]

def discover_heal_map():
    return v668.scan_scripts()

def probe_port(port, timeout=0.18):
    t0 = time.time()
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True, round((time.time() - t0) * 1000, 2)
    except OSError:
        return False, None

def build_snapshot():
    hm = discover_heal_map()
    known = {p for p, _ in MATRIX}
    full = list(MATRIX) + [(p, os.path.basename(v[0]).replace(".py", "").upper()) for p, v in sorted(hm.items()) if p not in known]
    nodes, up_cnt = [], 0
    for port, role in full:
        up, rtt = probe_port(port)
        if up:
            up_cnt += 1
        nodes.append({"port": port, "role": role, "online": up, "rtt_ms": rtt, "healable": port in hm})
    wan_up, _ = probe_port(53, timeout=0.3)
    snap = {"version": "v680", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "online_ports": up_cnt, "total_matrix": len(full), "wan_ready": wan_up, "nodes": nodes}
    try:
        open(STATE_FILE, "w", encoding="utf-8").write(json.dumps(snap))
    except OSError:
        pass
    return snap

def heal_target_port(port):
    hm = discover_heal_map()
    if port not in hm:
        return False, f"Port {port} not mapped"
    rel, pat, log_name = hm[port]
    res = subprocess.run([RELAUNCH_SH, os.path.join(BASE_DIR, rel), pat, os.path.join(PREFIX, "tmp", log_name)], capture_output=True, text=True, timeout=8)
    return res.returncode == 0, (res.stdout or res.stderr).strip() or f"Healed :{port}"

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path == "/" or self.path.startswith("/?"):
            snap = build_snapshot()
            rows = "".join(f"<tr><td>:{n['port']}</td><td>{n['role']}</td><td>{'ONLINE' if n['online'] else 'OFFLINE'}</td></tr>" for n in snap["nodes"])
            html = (
                f"<html><body style='background:#050b14;color:#7ef9ff;font-family:monospace;padding:16px'>"
                f"<h2>ASTRA DISCOVERY MESH (:8364) — {snap['online_ports']}/{snap['total_matrix']} ONLINE</h2>"
                f"<div style='margin:10px 0;display:flex;gap:10px;flex-wrap:wrap'>"
                f"<a href='http://localhost:8321' style='padding:8px 12px;background:#0a2540;color:#00ff88;border:1px solid #00ff88;text-decoration:none'>[OPEN 3D COCKPIT :8321]</a>"
                f"<button onclick='healAll(false)' style='padding:8px 12px;background:#102a43;color:#7ef9ff;border:1px solid #00e5ff;cursor:pointer;font-family:monospace'>[HEAL OFFLINE PORTS]</button>"
                f"<button onclick='healAll(true)' style='padding:8px 12px;background:#2b1900;color:#ffd54f;border:1px solid #ffb300;cursor:pointer;font-family:monospace'>[1-TAP FULL-MESH RESTART]</button>"
                f"<a href='/api/v679/export_report' style='padding:8px 12px;background:#0d2818;color:#69f0ae;border:1px solid #69f0ae;text-decoration:none'>[EXPORT HEALTH REPORT .JSON]</a>"
                f"</div><div id='op-status' style='margin:8px 0;color:#ffd54f'></div>"
                f"<table border='1' cellpadding='6' style='border-collapse:collapse;border-color:#1e3a5f'>{rows}</table>"
                f"<script>async function healAll(force){{const s=document.getElementById('op-status');s.textContent=force?'RESTARTING FULL MESH...':'HEALING OFFLINE PORTS...';const r=await fetch('/api/v679/heal_all',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{force}})}});const d=await r.json();s.textContent='DONE: '+d.processed+' PORTS PROCESSED — RELOADING...';setTimeout(()=>location.reload(),1200);}}</script>"
                f"<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        elif self.path.startswith("/health"):
            self._send_json(200, {"status": "ok", "service": "v680_discovery_mesh", "port": PORT})
        elif any(self.path.startswith(x) for x in ("/api/v664/discovery", "/api/v666/discovery", "/api/v668/discovery")):
            self._send_json(200, build_snapshot())
        elif self.path.startswith("/api/v668/catalog"):
            hm = discover_heal_map()
            self._send_json(200, {"count": len(hm), "ports": {str(k): v[0] for k, v in sorted(hm.items())}})
        elif self.path.startswith("/api/v675/healer_stats"):
            self._send_json(200, {"ok": True, "interval_sec": 15, **v675_heal.STATS})
        elif self.path.startswith("/api/v679/export_report"):
            rep, _ = v679.build_health_report(build_snapshot(), v675_heal.STATS)
            body = json.dumps(rep, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", "attachment; filename=astra_v679_health_report.json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/v682/cutover_status"):
            self._send_json(200, {"ok": True, **v682.get_cutover_state()})
        elif self.path.startswith("/api/v680/physical_twin"):
            st = v680.compute_physical_twin_state()
            st["cutover"] = v682.get_cutover_state()
            self._send_json(200, st)
        elif self.path.startswith("/api/v680/_skip"):
            self._send_json(200, v680.compute_physical_twin_state())
        else:
            self._send_json(404, {"error": "not_found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
        if self.path.startswith("/api/v666/heal_port"):
            ok, msg = heal_target_port(int(data.get("port", 0)))
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
        elif self.path.startswith("/api/v668/sync_usda"):
            snap = build_snapshot()
            out = v668.export_usda(snap)
            self._send_json(200, {"ok": True, "usda_path": out, "online_ports": snap["online_ports"], "timestamp": snap["timestamp"]})
        elif self.path.startswith("/api/v682/trigger_cutover"):
            self._send_json(200, {"ok": True, **v682.trigger_cutover()})
        elif self.path.startswith("/api/v679/heal_all"):
            self._send_json(200, v679.heal_full_mesh(discover_heal_map, probe_port, heal_target_port, bool(data.get("force", False))))
        else:
            self._send_json(404, {"error": "not_found"})

if __name__ == "__main__":
    v682.start_hourly_archiver(lambda: v679.build_health_report(build_snapshot(), v675_heal.STATS)[0])
    v675_heal.start_loop(probe_port, heal_target_port, ports=tuple(sorted(discover_heal_map().keys())))
    ReusableServer(("0.0.0.0", PORT), Handler).serve_forever()