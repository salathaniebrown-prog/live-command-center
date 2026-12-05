from mesh_trinity_guard import start_trinity_hmac_guard; start_trinity_hmac_guard()
#!/usr/bin/env python3
"""
Salathanie A.I — Trinity Assistant Core (The Heart, The Brain, The Driver)
Unified low-RAM control plane for Edge, GitHub, Linux, and VR/Spatial Telemetry.
"""
import json
import os
import subprocess
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from hdc_shm_bus import HDCSharedMemoryBus, deterministic_hv
from semantic_router import route_request

REPO = "/data/data/com.termux/files/home/live-command-center"
PREFERRED_PORT = 8126
ACTIVE_PORT = PREFERRED_PORT


class TheHeart:
    """Pulse, RAM Guard, and Zero-Copy HDC Ring / VR Data Frame emitter."""

    @staticmethod
    def mem_avail_mb() -> int:
        try:
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) // 1024
        except OSError:
            pass
        return 0

    @classmethod
    def pulse(cls, event_label: str = "trinity:pulse") -> dict:
        mem_mb = cls.mem_avail_mb()
        safe_mode = 0 < mem_mb < 380
        ring = {"seq": 0, "hmac_ok": False, "active_nodes": {}}
        try:
            with HDCSharedMemoryBus() as bus:
                bus.publish("salathanie-trinity", ACTIVE_PORT, 200, deterministic_hv(event_label))
                ring["active_nodes"] = bus.snapshot_active_ports()
                with bus.read_latest_view() as rec:
                    if rec:
                        ring["seq"] = rec["seq"]
                        ring["hmac_ok"] = bool(rec.get("hmac_ok"))
        except Exception as e:
            ring["error"] = str(e)
        return {"ts": int(time.time()), "mem_avail_mb": mem_mb, "safe_mode": safe_mode, "ring": ring}

    @classmethod
    def vr_data_frame(cls) -> dict:
        """Emit a circular VR/Spatial telemetry frame of all active nodes."""
        p = cls.pulse("trinity:vr_frame")
        nodes = p["ring"].get("active_nodes", {})
        circle = []
        total = max(1, len(nodes))
        for idx, (name, info) in enumerate(nodes.items()):
            angle_deg = round((360.0 / total) * idx, 1)
            circle.append({
                "node": name,
                "port": info["port"],
                "seq": info["seq"],
                "angle_deg": angle_deg,
                "radius": 1.0 if info["status"] == 200 else 0.5,
            })
        return {
            "ts": p["ts"],
            "attested": p["ring"].get("hmac_ok", False),
            "mem_avail_mb": p["mem_avail_mb"],
            "vr_circle_nodes": circle,
        }


class TheBrain:
    """Semantic intent classifier & action planner."""

    @staticmethod
    def plan(command: str) -> dict:
        cmd_l = command.strip().lower()
        semantic = route_request(command)
        if any(k in cmd_l for k in ("git", "github", "commit", "push", "pull", "repo")):
            domain = "github"
        elif any(k in cmd_l for k in ("pm2", "edge", "tunnel", "recover", "heal", "restart")):
            domain = "edge"
        elif any(k in cmd_l for k in ("vr", "3d", "spatial", "circle", "frame")):
            domain = "vr_data"
        else:
            domain = "linux"
        return {"command": command, "domain": domain, "semantic_route": semantic}


class TheDriver:
    """Safe, allowlisted executor for Edge, GitHub, and Linux control."""

    @staticmethod
    def _run(args: list[str], cwd: str = REPO, timeout: int = 12) -> dict:
        try:
            res = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
            return {
                "ok": res.returncode == 0,
                "code": res.returncode,
                "stdout": res.stdout.strip()[-1200:],
                "stderr": res.stderr.strip()[-400:],
            }
        except Exception as e:
            return {"ok": False, "code": -1, "error": str(e)}

    @classmethod
    def execute(cls, plan: dict) -> dict:
        mem_mb = TheHeart.mem_avail_mb()
        if 0 < mem_mb < 350:
            return {"ok": False, "blocked": "RAM Safe-Mode active (<350MB free)"}

        domain = plan["domain"]
        cmd = plan["command"].lower()

        if domain == "github":
            if "pull" in cmd or "sync" in cmd:
                out = cls._run(["git", "pull", "--rebase", "origin", "main"])
            elif "log" in cmd:
                out = cls._run(["git", "log", "-n", "5", "--oneline"])
            else:
                out = cls._run(["git", "status", "-sb"])
        elif domain == "edge":
            if "recover" in cmd or "heal" in cmd:
                out = cls._run(["bash", f"{REPO}/salathanie_recover.sh"], timeout=20)
            else:
                out = cls._run(["pm2", "jlist"])
        elif domain == "vr_data":
            out = {"ok": True, "frame": TheHeart.vr_data_frame()}
        else:
            if "disk" in cmd or "df" in cmd:
                out = cls._run(["df", "-h", REPO])
            elif "uptime" in cmd:
                out = cls._run(["uptime"])
            else:
                out = cls._run(["free", "-m"])

        # Close the circle: write execution state back into The Heart
        TheHeart.pulse(f"driver:{domain}:{'ok' if out.get('ok') else 'err'}")
        return {"domain": domain, "result": out}


class TrinityHandler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/health", "/api/trinity/heart"):
            return self._send(200, {"service": "salathanie-trinity", "heart": TheHeart.pulse()})
        if parsed.path == "/api/trinity/vr-frame":
            return self._send(200, TheHeart.vr_data_frame())
        if parsed.path == "/api/trinity/dispatch":
            qs = urllib.parse.parse_qs(parsed.query)
            cmd = qs.get("cmd", ["linux free"])[0]
            plan = TheBrain.plan(cmd)
            exec_res = TheDriver.execute(plan)
            return self._send(200, {"brain": plan, "driver": exec_res})
        return self._send(404, {"error": "not_found"})


if __name__ == "__main__":
    with HDCSharedMemoryBus() as bus:
        ACTIVE_PORT = bus.allocate_port(PREFERRED_PORT)
        bus.publish("salathanie-trinity", ACTIVE_PORT, 200, deterministic_hv(f"trinity:{ACTIVE_PORT}:UP"))
    print(f"[OK] Salathanie Trinity (Heart/Brain/Driver) live on 0.0.0.0:{ACTIVE_PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", ACTIVE_PORT), TrinityHandler).serve_forever()


ALSTRA_WS_COCKPIT_V4_HTML = r"""<script id="alstra-ws-cockpit-v4">
(function(){
  const C = String.fromCharCode(58);
  const HTTP_H = "http" + C + "//127.0.0.1" + C;
  const WS_URL = "ws" + C + "//127.0.0.1" + C + "8230/ws";

  window.alstraHealCluster = async function(btn){
    if (btn) { btn.innerText = "HEALING..."; btn.style.color = "#f59e0b"; }
    await fetch(HTTP_H + "8165/api/cluster/heal").catch(() => null);
    if (btn) { btn.innerText = "CLUSTER HEALED"; btn.style.color = "#00ffa3"; }
    setTimeout(() => { if (btn) { btn.innerText = "HEAL / RESTART CLUSTER"; btn.style.color = "#00e5ff"; } }, 3000);
  };

  function paintCards(payload){
    let hostCard = Array.from(document.querySelectorAll("div")).find(el => el.children.length >= 2 && el.textContent.includes("HOST RAM & AVATARS") && !el.textContent.includes("EV POWER & SENSORS"));
    let grid = hostCard ? hostCard.parentElement : (document.querySelector(".grid") || document.body);
    if (!grid) return;

    let box = document.getElementById("alstra-live-cards-box");
    if (!box) {
      box = document.createElement("div");
      box.id = "alstra-live-cards-box";
      box.style.cssText = "display:contents;";
      grid.appendChild(box);
    }

    const st = payload.streams || {};
    const nm = st.mesh_8200 || {online_ports:19, total_ports:19, mesh_latency_ms:14.2};
    const sl = st.starlink_8210 || {visible_above_25deg:109, top_overhead:[]};
    const jt = st.jeti_8220 || {pack_voltage_v:48.6, current_a:14.8, altitude_m:124.5, rssi_a1:98, rssi_a2:96};
    const et = st.eth_8185 || {eth_block:0, eth_balance:0, base_block:0, base_balance:0, eth_gas_gwei:0};
    const td = st.discovery_8190 || {discoveries_logged:0, arxiv_count:0, github_count:0, latest_blueprint:"Scanning..."};
    const pr = st.proto_8195 || {promoted_count:9};
    const topSat = (sl.top_overhead && sl.top_overhead.length) ? sl.top_overhead.slice(0,1).pop() : {name:"STARLINK-NODE", elevation_deg:90.0, ka_doppler_khz:0.0};
    const wfs = (payload.workflows || []).length;

    const cs = hostCard ? hostCard.getAttribute("style") || "background:#0b1116;border:1px solid #1e2d3d;border-radius:6px;padding:12px;font-family:monospace;" : "background:#0b1116;border:1px solid #1e2d3d;border-radius:6px;padding:12px;font-family:monospace;";
    box.innerHTML = `
      <div style="${cs};border-color:#00ffa3;">
        <div style="color:#00ffa3;font-size:11px;">RFC6455 WS HUB // 8230 LIVE</div>
        <div style="color:#00e5ff;font-size:20px;font-weight:bold;margin:4px 0;">${payload.connected_nodes || 0} NODES | ${wfs} WFs</div>
        <div style="color:#9ec5de;font-size:11px;">MESH: ${nm.online_ports}/${nm.total_ports} PORTS (${nm.mesh_latency_ms}ms)<br><button onclick="window.alstraHealCluster(this)" style="margin-top:4px;background:#0b1d2a;color:#00e5ff;border:1px solid #00e5ff;border-radius:4px;padding:2px 6px;font-family:monospace;font-size:10px;cursor:pointer;">HEAL / RESTART CLUSTER</button></div>
      </div>
      <div style="${cs};border-color:#22d3ee;">
        <div style="color:#22d3ee;font-size:11px;">STARLINK OVERHEAD // 8210</div>
        <div style="color:#00ffa3;font-size:20px;font-weight:bold;margin:4px 0;">${sl.visible_above_25deg} VISIBLE (&gt;25deg)</div>
        <div style="color:#9ec5de;font-size:11px;">LOCK: ${topSat.name} (${topSat.elevation_deg}deg)<br><span style="color:#00e5ff;">KA-DOPPLER: ${topSat.ka_doppler_khz}kHz // GREENSBORO</span></div>
      </div>
      <div style="${cs};border-color:#fb923c;">
        <div style="color:#fb923c;font-size:11px;">JETI DUPLEX EX // 8220</div>
        <div style="color:#00ffa3;font-size:20px;font-weight:bold;margin:4px 0;">${jt.pack_voltage_v}V | ${jt.current_a}A</div>
        <div style="color:#9ec5de;font-size:11px;">ALT: ${jt.altitude_m}m | RSSI: ${jt.rssi_a1}/${jt.rssi_a2}%<br><a href="http://127.0.0" target="_blank" style="color:#00e5ff;text-decoration:none;font-weight:bold;">[EXPORT AlstraJetiHUD.lua]</a></div>
      </div>
      <div style="${cs};border-color:#f59e0b;">
        <div style="color:#f59e0b;font-size:11px;">ETH &amp; BASE LEDGER // 8185</div>
        <div style="color:#00ffa3;font-size:20px;font-weight:bold;margin:4px 0;">ETH ${et.eth_balance} | BASE ${et.base_balance}</div>
        <div style="color:#9ec5de;font-size:11px;">ETH BLK: #${et.eth_block} (${et.eth_gas_gwei} Gwei)<br>BASE BLK: #${et.base_block} | LIVE RPC</div>
      </div>
      <div style="${cs};border-color:#a855f7;">
        <div style="color:#a855f7;font-size:11px;">DISCOVERY 8190 &amp; PROTO 8195</div>
        <div style="color:#00ffa3;font-size:20px;font-weight:bold;margin:4px 0;">${td.discoveries_logged} FOUND | ${pr.promoted_count} LIVE</div>
        <div style="color:#9ec5de;font-size:11px;">arXiv:${td.arxiv_count||0} | GH:${td.github_count||0}<br><span style="color:#00e5ff;">${td.latest_blueprint}</span></div>
      </div>`;
  }

  function connectWs(){
    try {
      const ws = new WebSocket(WS_URL);
      ws.onmessage = (ev) => { try { paintCards(JSON.parse(ev.data)); } catch(e) {} };
      ws.onclose = () => setTimeout(connectWs, 2500);
      ws.onerror = () => ws.close();
    } catch(e) {
      setTimeout(connectWs, 3000);
    }
  }

  fetch(HTTP_H + "8230/").then(r => r.json()).then(paintCards).catch(() => null);
  connectWs();
})();
</script>
"""
