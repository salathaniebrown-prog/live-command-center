#!/usr/bin/env python3
import sys
from pathlib import Path
_D = str(Path(__file__).resolve().parent)
if _D not in sys.path: sys.path.insert(0, _D)
import json, socket, threading, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from rpc_cors_bridge_v1143 import CORS_HEADERS, dispatch_http_rpc
from prom_metrics_v1140 import render_prometheus_metrics

CONSOLE_HTML = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>ASTRA Giant Remote 8355</title></head>
<body style="margin:0;background:#030712;color:#f8fafc;font:14px monospace;padding:16px;">
<h2 style="color:#38bdf8;margin:0 0 12px;">ASTRA DATACENTER GIANT REMOTE [PORT 8355]</h2>
<div id="grid" style="display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:720px;"></div>
<div id="dwdm-matrix" style="margin-top:12px;max-width:720px;background:#0f172a;border:1px solid #22d3ee;border-radius:8px;padding:10px;font-size:12px;"></div>
<pre id="out" style="margin-top:14px;background:#0f172a;border:1px solid #38bdf8;border-radius:8px;padding:12px;color:#4ade80;max-width:720px;overflow:auto;">READY // 127.0.0.1:8355</pre>
<script>
const cmds = new Array(
  new Array("SYNC EVPN MESH", "mesh.hypervisor_sync"),
  new Array("PRISM STORAGE AUTO", "storage.prism_evaluate"),
  new Array("AAP 3-TIER DEPLOY", "aap.dispatch_sim"),
  new Array("L1/L2 CACHE SWEEP", "cache.status"),
  new Array("ENTRA CLOUD SYNC", "identity.cloud_sync_status"),
  new Array("PROMETHEUS GAUGES", "metrics.prometheus"),
  new Array("SAT PHASES (EARTH TWIN)", "sat.phase_cycle"),
  new Array("GLOBAL 5-DC UPGRADE", "dc.global_upgrade")
);
const g = document.getElementById("grid");
cmds.forEach(([lbl, m]) => {
  const b = document.createElement("button"); b.textContent = lbl;
  b.style.cssText = "background:#0f172a;color:#e2e8f0;border:2px solid #38bdf8;border-radius:8px;padding:16px 10px;font:bold 13px monospace;cursor:pointer;";
  b.onclick = async () => {
    document.getElementById("out").textContent = "EXEC " + m + "...";
    const r = await fetch("/rpc", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 8355, method: m }) });
    document.getElementById("out").textContent = JSON.stringify((await r.json()).result, null, 2);
  };
  g.appendChild(b);
});
const sites=new Array(new Array("DC-ALPHA-GSO","Greensboro-NC",0.4,3.2),new Array("DC-BETA-PIE","Piedmont-East",1.8,3.2),new Array("DC-GAMMA-EU","Frankfurt",76.2,1.6),new Array("DC-DELTA-AP","Tokyo",148.5,1.6),new Array("DC-EPSILON-SA-AF","SA+AF-Edge",112.0,1.6));
const renderDwdm=()=>{const el=document.getElementById("dwdm-matrix");if(!el)return;el.innerHTML="<b style='color:#22d3ee'>GLOBAL 5-DC DWDM OPTICAL & LATENCY TELEMETRY (11.2 Tb/s AGGREGATE)</b><br>"+sites.map(([dc,reg,ms,tb])=>`<div style='display:flex;justify-content:space-between;border-top:1px solid #1e293b;padding:4px 0'><span>${dc} (${reg})</span><span style='color:#4ade80'>${(ms+(Math.random()*0.3)).toFixed(1)} ms | ${tb.toFixed(1)} Tb/s</span></div>`).join("");};
renderDwdm();setInterval(renderDwdm,3000);
</script></body></html>"""

class RpcHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        for k, v in CORS_HEADERS.items(): self.send_header(k, v)
        self.end_headers()
    def do_GET(self):
        is_prom = self.path.startswith("/metrics")
        body = render_prometheus_metrics() if is_prom else CONSOLE_HTML
        self.send_response(200)
        for k, v in CORS_HEADERS.items(): self.send_header(k, v)
        self.send_header("Content-Type", "text/plain; charset=utf-8" if is_prom else "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")
        code, hdrs, out = dispatch_http_rpc(raw)
        self.send_response(code)
        for k, v in hdrs.items(): self.send_header(k, v)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out.encode("utf-8"))
    def log_message(self, *_): pass

def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) == 0

if __name__ == "__main__":
    p = 8355 if port_open(8355) else (8311 if port_open(8311) else 8310)
    print(f"ACTIVE_RPC_PORT={p}")
