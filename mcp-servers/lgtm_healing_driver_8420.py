#!/usr/bin/env python3
import gc, json, os, socket, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8420
TARGETS = [
    ("SPINE-8395", 8395, "v933_single_process_spine.py"),
    ("MERKLE-8405", 8405, "v933_single_process_spine.py"),
    ("COCKPIT-8321", 8321, "mesh_3d_8321_host.py"),
    ("HYPERMESH-8325", 8325, "hypermesh_8325.py"),
    ("EARTH-8415", 8415, "earth_chrome_globe_8415.py"),
]
STATE = {"heals": 0, "last_heal": "NONE", "bottleneck": "CLEAR", "ports": {}, "traces": []}

def _probe_and_heal():
    base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
    tmp = os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")
    while True:
        try:
            avail = int([l.split()[1] for l in open("/proc/meminfo") if l.startswith("MemAvailable:")][0]) // 1024
        except Exception:
            avail = 512
        load1 = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.4
        STATE["bottleneck"] = "RAM_PRESSURE_TRIM" if avail < 420 else ("CPU_HIGH" if load1 > 6.5 else "OPTIMAL_ZERO_BOTTLENECK")
        if avail < 420:
            gc.collect()

        port_map = {}
        for name, p, script in TARGETS:
            t0 = time.perf_counter()
            ok = False
            try:
                with socket.create_connection(("127.0.0.1", p), timeout=0.6):
                    ok = True
            except Exception:
                ok = False
            ms = round((time.perf_counter() - t0) * 1000, 2)
            if not ok:
                STATE["heals"] += 1
                STATE["last_heal"] = f"{name} @ {time.strftime('%H:%M:%S')}"
                subprocess.Popen(
                    ["nice", "-n", "5", "python3", "-Ou", os.path.join(base, script)],
                    stdout=open(os.path.join(tmp, f"heal_{p}.log"), "a"),
                    stderr=subprocess.STDOUT, start_new_session=True
                )
            port_map[name] = {"port": p, "up": ok, "latency_ms": ms}
        STATE["ports"] = port_map
        STATE["avail_ram_mb"] = avail
        STATE["load_1m"] = load1
        STATE["ts"] = time.strftime("%H:%M:%S")
        STATE["traces"] = ([{"span": f"lgtm.probe.{STATE['ts']}", "bottleneck": STATE["bottleneck"], "heals": STATE["heals"]}] + STATE["traces"])[:8]
        time.sleep(10)

threading.Thread(target=_probe_and_heal, daemon=True).start()

def _redis_pubsub_listener():
    STATE["redis_events"] = {}
    while True:
        try:
            s = socket.create_connection(("127.0.0.1", 6379), timeout=5)
            s.settimeout(30)
            s.sendall(b"SUBSCRIBE astra:cooling astra:pc astra:crypto astra:dc astra:workflows\r\n")
            buf = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    break
                buf += chunk
                lines = buf.split(b"\r\n")
                buf = lines.pop()
                for i, ln in enumerate(lines):
                    if ln.startswith(b"astra:") and i + 2 < len(lines):
                        ch = ln.decode("utf-8", "ignore")
                        val = lines[i + 2].decode("utf-8", "ignore")
                        if val.startswith("{"):
                            STATE["redis_events"][ch] = json.loads(val)
        except Exception:
            time.sleep(3)

threading.Thread(target=_redis_pubsub_listener, daemon=True).start()

def _hydrate_redis_stream():
    STATE["stream_count"] = 0
    STATE["stream_history"] = []
    while True:
        try:
            s = socket.create_connection(("127.0.0.1", 6379), timeout=3)
            s.sendall(b"XLEN astra:stream\r\nXREVRANGE astra:stream + - COUNT 100\r\n")
            time.sleep(0.15)
            raw = s.recv(65536).decode("utf-8", "ignore")
            s.close()
            lines = [ln for ln in raw.splitlines() if ln and not ln.startswith(("*", "$", ":"))]
            if lines:
                entries = []
                cur = {}
                for ln in lines:
                    if "-" in ln and ln.split("-")[0].isdigit():
                        if cur:
                            entries.append(cur)
                        cur = {"id": ln}
                    elif cur:
                        cur.setdefault("fields", []).append(ln)
                if cur:
                    entries.append(cur)
                STATE["stream_count"] = len(entries)
                STATE["stream_history"] = entries[:15]
        except Exception:
            pass
        time.sleep(6)

threading.Thread(target=_hydrate_redis_stream, daemon=True).start()



HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LGTM + AI SELF-HEALING DRIVER (:8420)</title>
<style>
body{background:#020617;color:#e2e8f0;font:12px monospace;padding:12px}
.box{background:#0f172a;border:1px solid #38bdf8;border-radius:5px;padding:10px;margin-bottom:10px}
.ok{color:#22c55e}.warn{color:#f59e0b}
</style></head><body>
<div class="box"><b style="color:#38bdf8">DOCKER VIRTUAL MESH // GRAFANA LGTM + TEMPO + PROMETHEUS (:8420)</b><div id="hdr">Loading...</div></div>
<div class="box"><b>LIVE REDIS PUB/SUB EVENT FEED (astra:cooling · astra:pc · astra:crypto · astra:dc · astra:workflows)</b><pre id="rfeed" style="color:#4ade80">Subscribing to Redis channels...</pre></div>
<div class="box"><b>PORT BOTTLENECK &amp; TEMPO TRACE MATRIX</b><pre id="ports"></pre></div>
<script>
async function tick(){
  const d = await (await fetch('/api/lgtm')).json();
  document.getElementById('hdr').innerHTML = `STATUS: <span class="ok">${d.bottleneck}</span> | RAM: ${d.avail_ram_mb}MB | LOAD: ${d.load_1m} | AI HEALS: ${d.heals} (LAST: ${d.last_heal})`;
  document.getElementById('rfeed').textContent = JSON.stringify({stream_persisted_100: d.stream_count || 0, latest_stream: (d.stream_history || []).slice(0, 4), pubsub: d.redis_events || {}}, null, 2);
  document.getElementById('ports').textContent = JSON.stringify({ports:d.ports, tempo_traces:d.traces}, null, 2);
}
tick(); setInterval(tick, 4000);
</script><script src="http://localhost:3001/static/v997_top_nav_bar.js" defer></script>
</body></html>"""


def _render_prom_metrics():
    lines = [
        "# HELP astra_ai_heals_total Total self-healing driver restarts executed",
        "# TYPE astra_ai_heals_total counter",
        f"astra_ai_heals_total {STATE.get('heals', 0)}",
        "# HELP astra_avail_ram_mb Available Termux RAM in MB",
        "# TYPE astra_avail_ram_mb gauge",
        f"astra_avail_ram_mb {STATE.get('avail_ram_mb', 0)}",
        "# HELP astra_cpu_load_1m 1-minute system load average",
        "# TYPE astra_cpu_load_1m gauge",
        f"astra_cpu_load_1m {STATE.get('load_1m', 0.0)}",
        "# HELP astra_port_up Mesh target port reachability (1=UP, 0=DOWN)",
        "# TYPE astra_port_up gauge",
    ]
    for name, info in STATE.get("ports", {}).items():
        val = 1 if info.get("up") else 0
        lines.append(f'astra_port_up{{target="{name}",port="{info.get("port")}"}} {val}')
        lines.append(f'astra_port_latency_ms{{target="{name}",port="{info.get("port")}"}} {info.get("latency_ms", 0.0)}')

    try:
        scfg = os.path.expanduser("~/projects/GIT-BASH/config/v992_storage_io_latency.json")
        if os.path.exists(scfg):
            sdata = json.load(open(scfg))
            lines.append("# HELP astra_storage_kavg_ms Kernel queue latency in ms")
            lines.append("# TYPE astra_storage_kavg_ms gauge")
            lines.append("# HELP astra_storage_davg_ms Device/Array LUN latency in ms")
            lines.append("# TYPE astra_storage_davg_ms gauge")
            lines.append("# HELP astra_storage_gavg_ms Total Guest I/O latency in ms")
            lines.append("# TYPE astra_storage_gavg_ms gauge")
            for lun in sdata.get("luns", []):
                lid = lun.get("lun_id", "LUN")
                k, d = float(lun.get("kavg_ms", 0)), float(lun.get("davg_ms", 0))
                g = round(k + d, 2)
                lines.append(f'astra_storage_kavg_ms{{lun="{lid}"}} {k}')
                lines.append(f'astra_storage_davg_ms{{lun="{lid}"}} {d}')
                lines.append(f'astra_storage_gavg_ms{{lun="{lid}"}} {g}')
                if d > 10.0:
                    subprocess.run(["bash", os.path.expanduser("~/projects/GIT-BASH/scripts/tune_esxi_lun_mpio.sh"), lid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


    try:
        ecfg = os.path.expanduser("~/projects/GIT-BASH/config/v993_esxtop_diagnostics.json")
        if os.path.exists(ecfg):
            edata = json.load(open(ecfg))
            lines.append("# HELP astra_esxtop_cpu_ready_pct ESXi esxtop VM CPU Ready percentage (%RDY)")
            lines.append("# TYPE astra_esxtop_cpu_ready_pct gauge")
            lines.append("# HELP astra_esxtop_co_stop_pct ESXi esxtop VM SMP Co-Stop percentage (%CSTP)")
            lines.append("# TYPE astra_esxtop_co_stop_pct gauge")
            for vm in edata.get("vms", []):
                vname = vm.get("vm", "VM")
                lines.append(f'astra_esxtop_cpu_ready_pct{{vm="{vname}"}} {vm.get("rdy_pct", 0.0)}')
                lines.append(f'astra_esxtop_co_stop_pct{{vm="{vname}"}} {vm.get("cstp_pct", 0.0)}')
    except Exception:
        pass


    try:
        ncfg = os.path.expanduser("~/projects/GIT-BASH/config/v995_numa_vnuma_topology.json")
        if os.path.exists(ncfg):
            ndata = json.load(open(ncfg))
            lines.append("# HELP astra_numa_local_mem_gb NUMA local node memory in GB")
            lines.append("# TYPE astra_numa_local_mem_gb gauge")
            lines.append("# HELP astra_numa_remote_mem_gb NUMA cross-socket remote memory in GB")
            lines.append("# TYPE astra_numa_remote_mem_gb gauge")
            for n in ndata.get("host_numa_nodes", []):
                nid = n.get("node", "NUMA")
                lines.append(f'astra_numa_local_mem_gb{{node="{nid}"}} {n.get("local_mem_gb", 0)}')
                lines.append(f'astra_numa_remote_mem_gb{{node="{nid}"}} {n.get("remote_mem_gb", 0)}')
    except Exception:
        pass

    return "\n".join(lines) + "\n"

class ReuseServer(ThreadingHTTPServer):
    allow_reuse_address = True

class Handler(BaseHTTPRequestHandler):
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
        if self.path.startswith("/metrics"):
            body = _render_prom_metrics().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return
        is_api = self.path.startswith("/api")
        body = (json.dumps(STATE, indent=2) if is_api else HTML).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json" if is_api else "text/html; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    ReuseServer(("127.0.0.1", PORT), Handler).serve_forever()
