import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v441_bci_cortex_hud.js")

js_code = """(function(){
  if(document.getElementById("v441-bci-panel")) return;

  var box = document.createElement("div");
  box.id = "v441-bci-panel";
  box.style.cssText = "position:fixed;top:68px;right:14px;z-index:99997;background:rgba(7,10,24,0.96);border:1px solid #ec4899;border-radius:6px;color:#fce7f3;font-family:Calibri,sans-serif;font-size:11px;padding:8px 10px;box-shadow:0 0 14px rgba(236,72,153,0.3);width:295px;";

  box.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(236,72,153,0.35);padding-bottom:4px;margin-bottom:5px;'>" +
                  "<strong style='color:#f472b6;'>BCI CORTEX // ECOG+STENTRODE [v441]</strong>" +
                  "<div style='display:flex;gap:4px;'>" +
                  "<button id='v441-tts-btn' style='background:#500724;color:#fbcfe8;border:1px solid #ec4899;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:10px;padding:1px 5px;'>TTS:OFF</button>" +
                  "<button id='v441-min-btn' style='background:#1e1b4b;color:#c7d2fe;border:1px solid #818cf8;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:10px;padding:1px 5px;'>HIDE</button>" +
                  "</div></div>" +
                  "<div id='v441-body'>" +
                  "<div id='v441-metrics' style='color:#38bdf8;font-weight:bold;margin-bottom:3px;'>ECoG-64: -- uV | Stentrode-16 ERD: --% | V1: -- uA</div>" +
                  "<div id='v441-phos' style='display:flex;gap:2px;height:10px;margin-bottom:5px;'></div>" +
                  "<div id='v441-cmd' style='background:rgba(15,23,42,0.9);border-left:2px solid #ec4899;padding:3px 6px;color:#fde047;font-weight:bold;margin-bottom:3px;'>CMD: SYNCING...</div>" +
                  "<div id='v441-speech' style='color:#cbd5e1;font-size:10px;'>Context: Awaiting cortical intent stream...</div>" +
                  "</div>";

  document.body.appendChild(box);

  var ttsOn = false;
  var lastSpoken = "";
  document.getElementById("v441-tts-btn").onclick = function(){
    ttsOn = !ttsOn;
    this.textContent = ttsOn ? "TTS:ON" : "TTS:OFF";
    this.style.background = ttsOn ? "#be185d" : "#500724";
  };

  var hidden = false;
  document.getElementById("v441-min-btn").onclick = function(){
    hidden = !hidden;
    document.getElementById("v441-body").style.display = hidden ? "none" : "block";
    this.textContent = hidden ? "OPEN" : "HIDE";
  };

  function pollBCI(){
    fetch("http://localhost:8370/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d || !d.decoded_token) return;
        document.getElementById("v441-metrics").textContent = "ECoG-64: " + d.high_gamma_uv + "uV | ERD: " + d.beta_erd_pct + "% | V1: " + d.blindsight_ua + "uA";
        document.getElementById("v441-cmd").textContent = d.decoded_token + " -> " + d.mesh_command;
        document.getElementById("v441-speech").textContent = "Synth Context: " + d.synthesized_speech;

        var pRow = d.phosphene_row || Array.of();
        var bars = "";
        pRow.forEach(function(v){
          var op = Math.max(0.15, Number(v) || 0.2);
          bars += "<span style='flex:1;background:rgba(244,114,182," + op + ");border-radius:1px;'></span>";
        });
        document.getElementById("v441-phos").innerHTML = bars;

        if(ttsOn && d.synthesized_speech !== lastSpoken && "speechSynthesis" in window){
          lastSpoken = d.synthesized_speech;
          var u = new SpeechSynthesisUtterance(d.synthesized_speech);
          u.rate = 1.1;
          window.speechSynthesis.speak(u);
        }
      }).catch(function(){});
  }

  pollBCI();
  setInterval(pollBCI, 3000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v441_bci_cortex_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
for html_name in ("v439_dc_db_ai_cockpit.html", "chronicles_v13_8355.html", "hypermesh_8325.html"):
    p = os.path.join(base, html_name)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v441_bci_cortex_hud.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("MOUNTED v441 BCI HUD ON:", html_name)

sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8370" not in stxt:
        stxt = stxt.replace(
            '(8365, "DC+DB+AI MASTER", "v439_dc_db_ai_supervisor.py", "astra_v439_8365.log", False),',
            '(8365, "DC+DB+AI MASTER", "v439_dc_db_ai_supervisor.py", "astra_v439_8365.log", False),\n    (8370, "BCI ECOG/V1", "v441_bci_neural_spine.py", "astra_v441_bci_8370.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8370 BCI SPINE IN :8365 SUPERVISOR")
