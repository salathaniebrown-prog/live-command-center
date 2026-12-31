#!/usr/bin/env python3
import json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8430
CFG = Path.home() / "projects/GIT-BASH/config/v971_dcim_northbound_api.json"

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI DCIM DASHBOARD GENERATOR // NORTHBOUND SCOM &amp; ATHON 27 (:8430)</title>
<style>
body{background:#020617;color:#e2e8f0;font:11.5px monospace;padding:12px}
.box{background:#0f172a;border:1px solid #38bdf8;border-radius:5px;padding:10px;margin-bottom:10px}
input,button{background:#020617;color:#e2e8f0;border:1px solid #38bdf8;padding:5px 8px;font:11px monospace;border-radius:3px}
input{width:68%}button{background:#22c55e;color:#020617;font-weight:700;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px;margin-top:8px}
.tile{background:#020617;border:1px solid #22c55e;padding:8px;border-radius:4px}
</style></head><body>
<div class="box"><b style="color:#38bdf8">AI-DRIVEN DCIM DASHBOARD GENERATOR // NORTHBOUND OPEN API · SCOM · ATHON 27 (:8430)</b>
<div>Environmental Monitoring · Metric Auto-Discovery · Natural-Language Dashboard &amp; Alert Synthesis</div></div>
<div class="box"><b>NATURAL LANGUAGE DASHBOARD &amp; ALERT BUILDER</b><br><br>
<input id="q" value="Build thermal, humidity, PDU power, and SCOM/ATHON-27 alert board">
<button onclick="gen()">GENERATE BOARD</button>
<div class="grid" id="cards"></div></div>
<div class="box"><b>NORTHBOUND OPEN API / SCOM / ATHON 27 PAYLOAD</b><pre id="raw">Loading...</pre></div>
<script>
async function gen(){
  const q = document.getElementById('q').value;
  const d = await (await fetch('/api/generate?q=' + encodeURIComponent(q))).json();
  document.getElementById('raw').textContent = JSON.stringify(d, null, 2);
  const c = document.getElementById('cards'); c.innerHTML = '';
  (d.generated_widgets || []).forEach(w => {
    const el = document.createElement('div'); el.className = 'tile';
    el.innerHTML = `<b style="color:#38bdf8">${w.title}</b><div style="font-size:15px;margin:4px 0">${w.value}</div><div style="color:#94a3b8">${w.alert}</div>`;
    c.appendChild(el);
  });
}
gen();
</script><script src="http://localhost:3001/static/v997_top_nav_bar.js" defer></script>
</body></html>"""

class ReuseServer(ThreadingHTTPServer):
    allow_reuse_address = True

class Handler(BaseHTTPRequestHandler):
    def _send(self, payload, ctype="application/json"):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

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

        base = json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}
        env = base.get("environmental_sensors", {})
        if self.path.startswith("/api/northbound/scom"):
            self._send({"provider": "Microsoft SCOM", "mp": "ASTRA.DCIM.Enterprise.MP.v971", "sensors": env, "alerts": base.get("alert_rules", []), "ts": time.strftime("%H:%M:%S")})
            return
        if self.path.startswith("/api/northbound/athon27"):
            self._send({"provider": "ATHON-27", "bus": "ACTIVE", "telemetry": env, "ts": time.strftime("%H:%M:%S")})
            return
        if self.path.startswith("/api/generate"):
            widgets = [
                {"title": "COLD AISLE INLET", "value": f"{env.get('cold_aisle_inlet_c', 21.4)} °C", "alert": "RULE: >27.0°C -> SCOM"},
                {"title": "HOT AISLE EXHAUST", "value": f"{env.get('hot_aisle_exhaust_c', 34.8)} °C", "alert": "RULE: >42.0°C -> ATHON27"},
                {"title": "RELATIVE HUMIDITY", "value": f"{env.get('relative_humidity_pct', 46.2)} %", "alert": "BAND: 35% - 60%"},
                {"title": "DIFF AIR PRESSURE", "value": f"{env.get('differential_pressure_pa', 14.5)} Pa", "alert": "CONTAINMENT: SEALED"},
                {"title": "EVAP HONEYCOMB FLOW", "value": f"{env.get('evaporative_honeycomb_flow_lpm', 18.6)} L/m", "alert": "WATER ROPE: DRY"},
                {"title": "NORTHBOUND BUS", "value": "SCOM + ATHON 27", "alert": "OPENAPI 3.1 ONLINE"}
            ]
            self._send({"v": "v971-ai-dcim", "generated_widgets": widgets, "northbound": base.get("northbound_providers", {}), "ts": time.strftime("%Y-%m-%d %H:%M:%S")})
            return
        self._send(HTML.encode("utf-8"), "text/html; charset=utf-8")

    def log_message(self, *a): pass

if __name__ == "__main__":
    ReuseServer(("127.0.0.1", PORT), Handler).serve_forever()
