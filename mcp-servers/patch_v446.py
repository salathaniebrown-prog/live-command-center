import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8395" not in stxt:
        stxt = stxt.replace(
            '(8390, "CONTEXT AGENTS", "v445_context_subagents.py", "astra_v445_ctx_8390.log", True),',
            '(8390, "CONTEXT AGENTS", "v445_context_subagents.py", "astra_v445_ctx_8390.log", True),\n    (8395, "HW-CLOCK ROUTER", "v446_hw_clock_router.py", "astra_v446_hw_8395.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8395 HW-CLOCK ROUTER IN :8365 SUPERVISOR")

js_path = os.path.join(base, "v446_hw_router_hud.js")
js_code = """(function(){
  if(document.getElementById("v446-hw-card")) return;

  var card = document.createElement("div");
  card.id = "v446-hw-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #38bdf8;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#e0f2fe;";

  card.innerHTML = "<h2 style='color:#38bdf8;font-size:15px;border-bottom:1px solid #1e3a5f;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;'>" +
                   "<span>5. AUTOMATED AI HARDWARE TELEMETRY &amp; &mu;s CLOCK-ALIGNED MODEL ROUTER (:8395)</span>" +
                   "<button id='v446-route-btn' style='background:#0369a1;color:#ffffff;border:1px solid #38bdf8;border-radius:4px;padding:4px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>AUTO-ROUTE TASK</button></h2>" +
                   "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;'>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div id='v446-hw-line' style='color:#4ade80;font-weight:bold;font-size:13px;margin-bottom:4px;'>CPU: --% | RAM: --% | VRAM0: --%</div>" +
                   "<div id='v446-clk-line' style='color:#94a3b8;font-size:11px;margin-bottom:4px;'>Clock: -- us | Skew: -- us</div>" +
                   "<div id='v446-bn-line' style='color:#fbbf24;font-weight:bold;font-size:12px;'>Bottleneck: PROBING...</div>" +
                   "</div>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#38bdf8;font-weight:bold;font-size:12px;margin-bottom:4px;'>AUTONOMOUS MODEL DISPATCH LEDGER</div>" +
                   "<pre id='v446-log' style='background:#020617;border:1px solid #1e293b;border-radius:4px;padding:6px;font-size:11px;color:#bae6fd;max-height:110px;overflow:auto;'>Awaiting hardware-aware routing frames...</pre>" +
                   "</div></div>";

  document.body.appendChild(card);

  function pollRouter(url){
    fetch(url || "http://localhost:8395/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d || !d.hardware) return;
        var h = d.hardware;
        var c = d.clock_aligned || {};
        var r = d.active_route || {};
        document.getElementById("v446-hw-line").textContent = "CPU: " + h.cpu_pct + "% | RAM: " + h.ram_pct + "% (" + h.ram_used_mb + "/" + h.ram_total_mb + "MB) | VRAM0: " + h.vram0_pct + "% (" + h.vram0_used_gb + "/" + h.vram0_total_gb + "GB)";
        document.getElementById("v446-clk-line").textContent = "Monotonic: " + c.monotonic_us + " us | Boundary Skew: " + c.boundary_skew_us + " us (" + (c.precision || "1us") + ")";
        document.getElementById("v446-bn-line").textContent = "Bottleneck: " + d.bottleneck + " -> Routed: " + (r.model || "--") + " (" + (r.endpoint || "--") + ")";

        var recs = d.recent_decisions || Array.of();
        var lines = Array.of();
        recs.forEach(function(item){
          lines.push("[" + item.ts + " | " + item.skew_us + "us] " + item.task + " -> " + item.model + " (" + item.tier + ")");
        });
        document.getElementById("v446-log").textContent = lines.join("\\n");
      }).catch(function(){});
  }

  document.getElementById("v446-route-btn").onclick = function(){
    pollRouter("http://localhost:8395/route?task=MANUAL-CLUSTER-DISPATCH");
  };

  pollRouter();
  setInterval(function(){ pollRouter(); }, 1000);
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)

tag = chr(60) + 'script src="v446_hw_router_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v446_hw_router_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v446 HW-CLOCK ROUTER ON :8365 COCKPIT")
