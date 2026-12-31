import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v436_template_deck.js")

js_code = """(function(){
  if(document.getElementById("v436-wf-deck")) return;

  var box = document.createElement("div");
  box.id = "v436-wf-deck";
  box.style.cssText = "position:fixed;top:68px;left:14px;z-index:99996;background:rgba(6,13,24,0.95);border:1px solid #10b981;border-radius:6px;color:#ecfdf5;font-family:Calibri,sans-serif;font-size:12px;padding:8px 10px;box-shadow:0 0 14px rgba(16,185,129,0.25);width:290px;";

  box.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(16,185,129,0.35);padding-bottom:4px;margin-bottom:6px;'>" +
                  "<strong style='color:#34d399;'>WORKFLOW TEMPLATES [v436]</strong>" +
                  "<button id='v436-wf-min' style='background:#064e3b;color:#6ee7b7;border:1px solid #34d399;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;padding:1px 6px;'>HIDE</button>" +
                  "</div>" +
                  "<div id='v436-wf-list' style='display:flex;flex-direction:column;gap:4px;max-height:240px;overflow-y:auto;'>Loading templates...</div>" +
                  "<div id='v436-wf-foot' style='margin-top:6px;padding-top:4px;border-top:1px solid rgba(16,185,129,0.25);display:flex;justify-content:space-between;align-items:center;'>" +
                  "<span id='v436-wf-status' style='color:#94a3b8;font-size:10px;'>8 Archetypes Ready</span>" +
                  "<button id='v436-run-all' style='background:#059669;color:#ffffff;border:none;border-radius:4px;padding:3px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>COPY RUN-ALL</button>" +
                  "</div>";

  document.body.appendChild(box);

  var hidden = false;
  document.getElementById("v436-wf-min").onclick = function(){
    hidden = !hidden;
    document.getElementById("v436-wf-list").style.display = hidden ? "none" : "flex";
    document.getElementById("v436-wf-foot").style.display = hidden ? "none" : "flex";
    this.textContent = hidden ? "OPEN" : "HIDE";
  };

  document.getElementById("v436-run-all").onclick = function(){
    var cmd = "bash ~/projects/GIT-BASH/custom_wfs/wf_08_chained_master_pipeline.sh";
    if(navigator.clipboard) navigator.clipboard.writeText(cmd);
    document.getElementById("v436-wf-status").textContent = "Copied RUN-ALL cmd!";
  };

  fetch("http://localhost:8355/v436_templates_manifest.json?t=" + Date.now())
    .then(function(r){ return r.json(); })
    .then(function(d){
      var items = (d && d.templates) ? d.templates : Array.of();
      var list = document.getElementById("v436-wf-list");
      list.innerHTML = "";
      items.forEach(function(t){
        var row = document.createElement("div");
        row.style.cssText = "background:rgba(15,23,42,0.88);border:1px solid rgba(52,211,153,0.3);border-radius:4px;padding:4px 6px;cursor:pointer;";
        row.innerHTML = "<div style='display:flex;justify-content:space-between;'><strong style='color:#6ee7b7;font-size:11px;'>" + t.title + "</strong><span style='color:#fbbf24;font-size:10px;'>" + t.category + "</span></div>" +
                        "<div style='color:#cbd5e1;font-size:10px;'>" + t.desc + "</div>";
        row.onclick = function(){
          var runner = t.script.endsWith(".py") ? "python3 ~/projects/GIT-BASH/custom_wfs/" + t.script : "bash ~/projects/GIT-BASH/custom_wfs/" + t.script;
          if(navigator.clipboard) navigator.clipboard.writeText(runner);
          document.getElementById("v436-wf-status").textContent = "Copied: " + t.script;
        };
        list.appendChild(row);
      });
    })
    .catch(function(){
      document.getElementById("v436-wf-list").textContent = "Manifest offline (:8355)";
    });
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v436_template_deck.js"' + chr(62) + chr(60) + '/script' + chr(62)
for html_name in ("chronicles_v13_8355.html", "astra_master_8350.html", "hypermesh_8325.html"):
    p = os.path.join(base, html_name)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v436_template_deck.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("MOUNTED v436 ON:", html_name)
