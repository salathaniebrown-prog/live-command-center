import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v432_apex8360_card.js")

js_code = """(function(){
  if(document.getElementById("v432-apex-8360")) return;
  var card = document.createElement("div");
  card.id = "v432-apex-8360";
  card.style.cssText = "position:fixed;bottom:14px;right:14px;z-index:99998;background:rgba(8,16,28,0.95);border:1px solid #38bdf8;border-radius:6px;color:#e0f2fe;font-family:Calibri,sans-serif;font-size:12px;padding:8px 12px;box-shadow:0 0 12px rgba(56,189,248,0.25);min-width:210px;";
  card.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;'><strong style='color:#38bdf8;'>APEX SPINE :8360</strong><span id='v432-8360-dot' style='color:#facc15;'>PROBING</span></div><div id='v432-8360-meta' style='color:#94a3b8;font-size:11px;margin-bottom:6px;'>v381_apex_spine_8360.py</div><div style='display:flex;gap:8px;'><a href='http://localhost:8360' target='_blank' style='color:#00f0ff;text-decoration:none;font-weight:bold;'>[OPEN :8360]</a><span id='v432-8360-ms' style='color:#64748b;'>-- ms</span></div>";
  document.body.appendChild(card);

  function probe8360(){
    var t0 = performance.now();
    fetch("http://localhost:8360/", { mode: "no-cors" })
      .then(function(){
        var dt = Math.round(performance.now() - t0);
        var dot = document.getElementById("v432-8360-dot");
        var ms = document.getElementById("v432-8360-ms");
        if(dot){ dot.textContent = "ONLINE"; dot.style.color = "#4ade80"; }
        if(ms){ ms.textContent = dt + " ms"; }
      })
      .catch(function(){
        var dot = document.getElementById("v432-8360-dot");
        var ms = document.getElementById("v432-8360-ms");
        if(dot){ dot.textContent = "OFFLINE"; dot.style.color = "#f87171"; }
        if(ms){ ms.textContent = "DOWN"; }
      });
  }
  probe8360();
  setInterval(probe8360, 5000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

html_path = os.path.join(base, "chronicles_v13_8355.html")
tag = chr(60) + 'script src="v432_apex8360_card.js"' + chr(62) + chr(60) + '/script' + chr(62)

if os.path.exists(html_path):
    txt = open(html_path, "r", encoding="utf-8").read()
    if "v432_apex8360_card.js" not in txt:
        if chr(60) + "/body" + chr(62) in txt:
            txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        else:
            txt += "\n" + tag
        open(html_path, "w", encoding="utf-8").write(txt)
        print("PATCHED:", html_path)
    else:
        print("ALREADY PATCHED:", html_path)
