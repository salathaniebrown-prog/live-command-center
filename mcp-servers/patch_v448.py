import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8405" not in stxt:
        stxt = stxt.replace(
            '(8400, "K8S DRA+GPU OP", "v447_k8s_dra_gpu_operator.py", "astra_v447_k8s_8400.log", True),',
            '(8400, "K8S DRA+GPU OP", "v447_k8s_dra_gpu_operator.py", "astra_v447_k8s_8400.log", True),\n    (8405, "AI RAM GOV+NDFC", "v448_ai_ram_governor_ndfc.py", "astra_v448_gov_8405.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8405 AI RAM GOV+NDFC IN :8365 SUPERVISOR")

js_path = os.path.join(base, "v448_ai_ram_hud.js")
js_code = """(function(){
  if(document.getElementById("v448-gov-card")) return;

  var card = document.createElement("div");
  card.id = "v448-gov-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #f43f5e;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#ffe4e6;";

  card.innerHTML = "<h2 style='color:#fb7185;font-size:15px;border-bottom:1px solid #881337;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;'>" +
                   "<span>7. AUTONOMOUS AI RAM GOVERNOR &amp; K8S->NDFC FABRIC SYNC (:8405)</span>" +
                   "<div style='display:flex;gap:5px;'>" +
                   "<button id='v448-strict' style='background:#881337;color:#ffe4e6;border:1px solid #fb7185;border-radius:4px;padding:4px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>RAM DOWN (STRICT)</button>" +
                   "<button id='v448-nom' style='background:#0f172a;color:#38bdf8;border:1px solid #38bdf8;border-radius:4px;padding:4px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>NOMINAL</button>" +
                   "<button id='v448-turbo' style='background:#064e3b;color:#6ee7b7;border:1px solid #34d399;border-radius:4px;padding:4px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>RAM UP (TURBO)</button>" +
                   "<button id='v448-clamp' style='background:#be123c;color:#ffffff;border:none;border-radius:4px;padding:4px 9px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>AI CLAMP NOW</button>" +
                   "</div></h2>" +
                   "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;'>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div id='v448-ram-line' style='color:#4ade80;font-weight:bold;font-size:13px;margin-bottom:4px;'>AI Mode: -- | Free: -- MB | PSI: --</div>" +
                   "<div id='v448-dec-line' style='color:#fde047;font-size:12px;'>Decision: Probing AI RAM Governor...</div>" +
                   "</div>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#38bdf8;font-weight:bold;font-size:12px;margin-bottom:4px;'>K8S DRA -> CISCO NDFC 9000V VXLAN/EVPN BRIDGE</div>" +
                   "<div id='v448-ndfc-line' style='color:#cbd5e1;font-size:12px;'>VNI Span: -- | Status: --</div>" +
                   "</div></div>";

  document.body.appendChild(card);

  function callGov(url){
    fetch(url || "http://localhost:8405/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d) return;
        document.getElementById("v448-ram-line").textContent = "Mode: " + d.ai_mode + " (Floor " + d.floor_mb + "MB) | Free: " + d.ram_avail_mb + "MB (" + d.ram_used_pct + "% used) | PSI avg10: " + d.psi_some_avg10;
        document.getElementById("v448-dec-line").textContent = "AI Action (#" + d.actions_taken + "): " + d.ai_decision;
        if(d.ndfc_fabric){
          document.getElementById("v448-ndfc-line").textContent = "Pods: " + d.ndfc_fabric.active_pods + " -> " + d.ndfc_fabric.vni_range + " | " + d.ndfc_fabric.evpn_status + " @ " + d.ndfc_fabric.last_vni_sync;
        }
      }).catch(function(){});
  }

  document.getElementById("v448-strict").onclick = function(){ callGov("http://localhost:8405/mode?set=STRICT"); };
  document.getElementById("v448-nom").onclick = function(){ callGov("http://localhost:8405/mode?set=NOMINAL"); };
  document.getElementById("v448-turbo").onclick = function(){ callGov("http://localhost:8405/mode?set=TURBO"); };
  document.getElementById("v448-clamp").onclick = function(){ callGov("http://localhost:8405/clamp"); };

  callGov();
  setInterval(function(){ callGov(); }, 3000);
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)

tag = chr(60) + 'script src="v448_ai_ram_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v448_ai_ram_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v448 AI RAM GOVERNOR & NDFC SYNC ON :8365 COCKPIT")
