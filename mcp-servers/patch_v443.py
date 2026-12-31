import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v443_otel_hud.js")

js_code = """(function(){
  if(document.getElementById("v443-otel-card")) return;

  var card = document.createElement("div");
  card.id = "v443-otel-card";
  card.style.cssText = "position:fixed;bottom:14px;left:335px;z-index:99996;background:rgba(5,14,26,0.96);border:1px solid #06b6d4;border-radius:6px;color:#cffafe;font-family:Calibri,sans-serif;font-size:11px;padding:7px 10px;box-shadow:0 0 14px rgba(6,182,212,0.28);width:320px;";

  card.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(6,182,212,0.35);padding-bottom:3px;margin-bottom:5px;'>" +
                   "<strong style='color:#22d3ee;'>GPU PROOF + SPARK + OTEL/ES [v443]</strong>" +
                   "<button id='v443-min' style='background:#083344;color:#a5f3fc;border:1px solid #06b6d4;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:10px;padding:1px 5px;'>HIDE</button>" +
                   "</div>" +
                   "<div id='v443-body'>" +
                   "<div id='v443-gpu' style='color:#4ade80;font-weight:bold;margin-bottom:3px;'>GPU: Sampling 250ms TFLOPS proof...</div>" +
                   "<div id='v443-spark' style='color:#fbbf24;margin-bottom:3px;'>SPARK: Stage -- (--/--)</div>" +
                   "<div style='background:#0f172a;height:6px;border-radius:3px;overflow:hidden;margin-bottom:4px;'><div id='v443-bar' style='background:#06b6d4;height:100%;width:0%;'></div></div>" +
                   "<div id='v443-trace' style='color:#94a3b8;font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>W3C traceparent: --</div>" +
                   "</div>";

  document.body.appendChild(card);

  var folded = false;
  document.getElementById("v443-min").onclick = function(){
    folded = !folded;
    document.getElementById("v443-body").style.display = folded ? "none" : "block";
    this.textContent = folded ? "OPEN" : "HIDE";
  };

  var activeTrace = "00-" + Array.from({length:32}, function(){ return Math.floor(Math.random()*16).toString(16); }).join("") + "-" + Array.from({length:16}, function(){ return Math.floor(Math.random()*16).toString(16); }).join("") + "-01";

  function pollOTel(){
    fetch("http://localhost:8380/", { headers: { "traceparent": activeTrace } })
      .then(function(r){
        var nextTp = r.headers.get("traceparent");
        if(nextTp) activeTrace = nextTp;
        return r.json();
      })
      .then(function(d){
        if(!d || !d.gpu_proof) return;
        var g = d.gpu_proof;
        var s = d.spark || {};
        var es = d.es_sink || {};
        document.getElementById("v443-gpu").textContent = "GPU " + g.sm_util_pct + "% [" + (g.compute_verified ? "VERIFIED" : "IDLE") + "] | " + g.tensor_tflops + " TFLOPS | " + g.vram_bw_gbs + " GB/s (#" + g.proof_sig + ")";
        document.getElementById("v443-spark").textContent = "SPARK " + s.stage + " | " + s.tasks_done + "/" + s.tasks_total + " (" + s.progress_pct + "%) | Shuf " + s.shuffle_mb + "MB";
        document.getElementById("v443-bar").style.width = (s.progress_pct || 0) + "%";
        document.getElementById("v443-trace").textContent = "TP: " + (d.propagated_traceparent || activeTrace) + " | ES: " + (es.spans_shipped || 0);
      }).catch(function(){});
  }

  pollOTel();
  setInterval(pollOTel, 500);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v443_otel_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
for html_name in ("v439_dc_db_ai_cockpit.html", "chronicles_v13_8355.html", "hypermesh_8325.html"):
    p = os.path.join(base, html_name)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v443_otel_hud.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("MOUNTED v443 OTEL/GPU/SPARK HUD ON:", html_name)

sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8380" not in stxt:
        stxt = stxt.replace(
            '(8375, "BCI->LLM BRIDGE", "v442_bci_llm_bridge.py", "astra_v442_llm_8375.log", True),',
            '(8375, "BCI->LLM BRIDGE", "v442_bci_llm_bridge.py", "astra_v442_llm_8375.log", True),\n    (8380, "OTEL/GPU/SPARK", "v443_otel_gpu_spark_spine.py", "astra_v443_otel_8380.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8380 OTEL/GPU/SPARK SPINE IN :8365 SUPERVISOR")
