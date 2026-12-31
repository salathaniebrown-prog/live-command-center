import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v430_bus_banner.js")

js_code = """(function(){
  if(document.getElementById("v430-bus-bar")) return;
  var bar = document.createElement("div");
  bar.id = "v430-bus-bar";
  bar.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:99999;background:rgba(6,14,24,0.94);border-bottom:1px solid #00f0ff;color:#00f0ff;font-family:Calibri,sans-serif;font-size:12px;padding:4px 12px;display:flex;justify-content:space-between;align-items:center;";
  bar.innerHTML = "<span id='v430-bus-txt'>[v430 MISSION BUS] Syncing with :8355...</span><a href='http://localhost:8355' style='color:#ffd166;text-decoration:none;font-weight:bold;'>[RETURN :8355]</a>";
  document.body.prepend(bar);
  function pollBus(){
    fetch("http://localhost:8355/api/v13/mission_bus")
      .then(function(r){ return r.json(); })
      .then(function(d){
        var rows = (d && d.directives) ? d.directives : Array.of();
        var el = document.getElementById("v430-bus-txt");
        if(el && rows.length > 0){
          var top = rows[0];
          el.textContent = "[v430 BUS #" + (top.id || "-") + " | " + (top.source || "CORE") + "] " + (top.directive || "NOMINAL");
        }
      }).catch(function(){});
  }
  pollBus();
  setInterval(pollBus, 5000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v430_bus_banner.js"' + chr(62) + chr(60) + '/script' + chr(62)
targets = ("nexus_nb07_8340.html", "astra_lab_8335.html", "ue6_datacenter_8330.html")

for name in targets:
    p = os.path.join(base, name)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v430_bus_banner.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("PATCHED:", name)
