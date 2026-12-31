import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v441_bci_cortex_hud.js")

if os.path.exists(js_path):
    txt = open(js_path, "r", encoding="utf-8").read()
    if "v442-llm-out" not in txt:
        txt = txt.replace(
            "<div id='v441-speech' style='color:#cbd5e1;font-size:10px;'>Context: Awaiting cortical intent stream...</div>",
            "<div id='v441-speech' style='color:#cbd5e1;font-size:10px;margin-bottom:3px;'>Context: Awaiting cortical intent stream...</div>" +
            "<div id='v442-llm-out' style='background:rgba(30,27,75,0.9);border-left:2px solid #818cf8;padding:3px 6px;color:#c7d2fe;font-size:10px;'>[v442 LLM :8375] Syncing model synthesis...</div>"
        )
        poll_addon = """
    fetch("http://localhost:8375/")
      .then(function(r){ return r.json(); })
      .then(function(m){
        var el = document.getElementById("v442-llm-out");
        if(el && m && m.llm_response){
          el.textContent = "[" + (m.engine || "LLM") + "] " + m.llm_response;
        }
      }).catch(function(){});
"""
        txt = txt.replace("  pollBCI();", poll_addon + "\n  pollBCI();")
        open(js_path, "w", encoding="utf-8").write(txt)
        print("UPGRADED v441_bci_cortex_hud.js WITH v442 LLM STREAM")

sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8375" not in stxt:
        stxt = stxt.replace(
            '(8370, "BCI ECOG/V1", "v441_bci_neural_spine.py", "astra_v441_bci_8370.log", True),',
            '(8370, "BCI ECOG/V1", "v441_bci_neural_spine.py", "astra_v441_bci_8370.log", True),\n    (8375, "BCI->LLM BRIDGE", "v442_bci_llm_bridge.py", "astra_v442_llm_8375.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8375 BCI->LLM BRIDGE IN :8365 SUPERVISOR")
