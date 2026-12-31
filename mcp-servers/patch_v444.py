import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8385" not in stxt:
        stxt = stxt.replace(
            '(8380, "OTEL/GPU/SPARK", "v443_otel_gpu_spark_spine.py", "astra_v443_otel_8380.log", True),',
            '(8380, "OTEL/GPU/SPARK", "v443_otel_gpu_spark_spine.py", "astra_v443_otel_8380.log", True),\n    (8385, "MEM-COMPRESS AI", "v444_mem_compress_reclaimer.py", "astra_v444_mem_8385.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8385 MEM-COMPRESS AI IN :8365 SUPERVISOR")

js_path = os.path.join(base, "v444_mem_hud.js")
js_code = """(function(){
  if(document.getElementById("v444-mem-bar")) return;
  var bar = document.createElement("div");
  bar.id = "v444-mem-bar";
  bar.style.cssText = "position:fixed;top:10px;right:330px;z-index:99998;background:rgba(6,24,18,0.96);border:1px solid #10b981;border-radius:6px;color:#d1fae5;font-family:Calibri,sans-serif;font-size:11px;padding:6px 10px;display:flex;align-items:center;gap:8px;box-shadow:0 0 12px rgba(16,185,129,0.28);";
  bar.innerHTML = "<span id='v444-mem-txt'>[v444 MEM-COMPRESS] Probing RAM...</span>" +
                  "<button id='v444-reclaim-btn' style='background:#059669;color:#ffffff;border:none;border-radius:4px;padding:3px 7px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>RECLAIM RAM</button>";
  document.body.appendChild(bar);

  function updateMem(url){
    fetch(url || "http://localhost:8385/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        var el = document.getElementById("v444-mem-txt");
        if(el && d){
          el.textContent = "[v444 " + d.platform + "] RAM: " + d.ram_used_pct + "% (" + d.ram_avail_mb + "MB Free) | ZRAM: " + d.zram_swap_used_mb + "MB | Trims: " + d.reclaim_runs;
        }
      }).catch(function(){});
  }

  document.getElementById("v444-reclaim-btn").onclick = function(){
    document.getElementById("v444-mem-txt").textContent = "Trimming idle working sets + WAL...";
    updateMem("http://localhost:8385/reclaim");
  };

  updateMem();
  setInterval(function(){ updateMem(); }, 5000);
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)

tag = chr(60) + 'script src="v444_mem_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v444_mem_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v444 MEM-COMPRESS BAR ON :8365 COCKPIT")
