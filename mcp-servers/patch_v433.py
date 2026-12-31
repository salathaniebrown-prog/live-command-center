import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v433_mesh_control.js")

js_code = """(function(){
  if(document.getElementById("v433-ctrl-dock")) return;

  var nodes = Array.of(
    { port: 8355, name: "CHRONICLES V13" },
    { port: 8350, name: "MASTER CMD" },
    { port: 8360, name: "APEX SPINE" },
    { port: 8340, name: "NEXUS NB-07" },
    { port: 8335, name: "EXEC LAB" },
    { port: 8330, name: "UE6 / NDFC" },
    { port: 8325, name: "HYPERMESH 5D" },
    { port: 8321, name: "UNITREE 3D" },
    { port: 8310, name: "MCP / ROS2" }
  );

  var dock = document.createElement("div");
  dock.id = "v433-ctrl-dock";
  dock.style.cssText = "position:fixed;bottom:14px;left:14px;z-index:99999;background:rgba(5,12,22,0.96);border:1px solid #00f0ff;border-radius:6px;color:#e0f2fe;font-family:Calibri,sans-serif;font-size:12px;padding:8px 10px;box-shadow:0 0 14px rgba(0,240,255,0.28);min-width:250px;max-width:310px;";

  var hdr = "<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(0,240,255,0.3);padding-bottom:4px;margin-bottom:6px;'>" +
            "<strong style='color:#00f0ff;letter-spacing:0.5px;'>ASTRA 9-PORT CONTROL [v433]</strong>" +
            "<button id='v433-toggle' style='background:#0f172a;color:#38bdf8;border:1px solid #38bdf8;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;padding:1px 6px;'>HIDE</button>" +
            "</div>";

  var grid = "<div id='v433-grid' style='display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-bottom:6px;'>";
  nodes.forEach(function(n){
    var isCur = (String(window.location.port) === String(n.port));
    var border = isCur ? "1px solid #ffd166" : "1px solid rgba(56,189,248,0.35)";
    grid += "<a href='http://localhost:" + n.port + "' style='display:flex;justify-content:space-between;align-items:center;padding:3px 6px;background:rgba(15,23,42,0.85);border:" + border + ";border-radius:4px;text-decoration:none;color:#f8fafc;'>" +
            "<span style='font-size:11px;'>:" + n.port + " " + n.name + "</span>" +
            "<span id='v433-st-" + n.port + "' style='color:#facc15;font-weight:bold;font-size:10px;'>..</span>" +
            "</a>";
  });
  grid += "</div>";

  var actions = "<div id='v433-actions' style='display:flex;justify-content:space-between;align-items:center;gap:6px;'>" +
                "<button id='v433-snap-btn' style='flex:1;background:#082f49;color:#38bdf8;border:1px solid #38bdf8;border-radius:4px;padding:4px 6px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>WAL SNAPSHOT</button>" +
                "<button id='v433-heal-btn' style='flex:1;background:#064e3b;color:#4ade80;border:1px solid #4ade80;border-radius:4px;padding:4px 6px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>SYNC / HEAL</button>" +
                "</div>" +
                "<div id='v433-msg' style='margin-top:4px;color:#94a3b8;font-size:10px;text-align:right;'>Ready // Node-01</div>";

  dock.innerHTML = hdr + grid + actions;
  document.body.appendChild(dock);

  var collapsed = false;
  document.getElementById("v433-toggle").onclick = function(){
    collapsed = !collapsed;
    document.getElementById("v433-grid").style.display = collapsed ? "none" : "grid";
    document.getElementById("v433-actions").style.display = collapsed ? "none" : "flex";
    this.textContent = collapsed ? "OPEN" : "HIDE";
  };

  function probeAll(){
    nodes.forEach(function(n){
      var t0 = performance.now();
      fetch("http://localhost:" + n.port + "/", { mode: "no-cors" })
        .then(function(){
          var ms = Math.round(performance.now() - t0);
          var el = document.getElementById("v433-st-" + n.port);
          if(el){ el.textContent = ms + "ms"; el.style.color = "#4ade80"; }
        })
        .catch(function(){
          var el = document.getElementById("v433-st-" + n.port);
          if(el){ el.textContent = "OFF"; el.style.color = "#f87171"; }
        });
    });
  }

  document.getElementById("v433-snap-btn").onclick = function(){
    var msg = document.getElementById("v433-msg");
    msg.textContent = "Triggering WAL backup...";
    fetch("http://localhost:8355/api/v13/wal_snapshot", { mode: "no-cors" })
      .then(function(){ msg.textContent = "WAL Snapshot requested (:8355)"; })
      .catch(function(){ msg.textContent = "Snapshot ping failed"; });
  };

  document.getElementById("v433-heal-btn").onclick = function(){
    var msg = document.getElementById("v433-msg");
    msg.textContent = "Probing 9-port mesh...";
    probeAll();
    setTimeout(function(){ msg.textContent = "9-Port Mesh Synced"; }, 600);
  };

  probeAll();
  setInterval(probeAll, 6000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v433_mesh_control.js"' + chr(62) + chr(60) + '/script' + chr(62)
html_files = Array = tuple(f for f in os.listdir(base) if f.endswith(".html"))

for name in html_files:
    p = os.path.join(base, name)
    txt = open(p, "r", encoding="utf-8").read()
    if "v433_mesh_control.js" not in txt:
        if chr(60) + "/body" + chr(62) in txt:
            txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        else:
            txt += "\n" + tag
        open(p, "w", encoding="utf-8").write(txt)
        print("MOUNTED v433 ON:", name)
