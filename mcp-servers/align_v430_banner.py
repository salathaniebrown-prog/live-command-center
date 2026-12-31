import os, json, urllib.request

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
raw = urllib.request.urlopen("http://localhost:8355/api/v13/mission_bus", timeout=3).read().decode()
data = json.loads(raw)

list_key = next((k for k, v in data.items() if isinstance(v, list)), "directives")
sample = data[list_key][0] if data.get(list_key) else {}
src_key = next((k for k in ("source", "sender", "origin", "node", "actor", "service") if k in sample), "id")
msg_key = next((k for k in ("directive", "message", "msg", "payload", "text", "status") if k in sample), "id")

js_code = f"""(function(){{
  if(document.getElementById("v430-bus-bar")) return;
  var bar = document.createElement("div");
  bar.id = "v430-bus-bar";
  bar.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:99999;background:rgba(6,14,24,0.94);border-bottom:1px solid #00f0ff;color:#00f0ff;font-family:Calibri,sans-serif;font-size:12px;padding:4px 12px;display:flex;justify-content:space-between;align-items:center;";
  bar.innerHTML = "<span id='v430-bus-txt'>[v430 MISSION BUS] Syncing with :8355...</span><a href='http://localhost:8355' style='color:#ffd166;text-decoration:none;font-weight:bold;'>[RETURN :8355]</a>";
  document.body.prepend(bar);
  function pollBus(){{
    fetch("http://localhost:8355/api/v13/mission_bus")
      .then(function(r){{ return r.json(); }})
      .then(function(d){{
        var rows = (d && d["{list_key}"]) ? d["{list_key}"] : Array.of();
        var el = document.getElementById("v430-bus-txt");
        if(el && rows.length > 0){{
          var top = rows[0];
          el.textContent = "[v430 BUS #" + (top.id || "-") + " | " + (top["{src_key}"] || "NODE-01") + "] " + (top["{msg_key}"] || "NOMINAL");
        }}
      }}).catch(function(){{}});
  }}
  pollBus();
  setInterval(pollBus, 5000);
}})();
"""

with open(os.path.join(base, "v430_bus_banner.js"), "w", encoding="utf-8") as f:
    f.write(js_code)
print("ALIGNED KEYS -> list:", list_key, "src:", src_key, "msg:", msg_key)
