import os

html_path = os.path.expanduser("~/projects/GIT-BASH/mcp-servers/v439_dc_db_ai_cockpit.html")
lt = chr(60)
gt = chr(62)

page = f"""{lt}!DOCTYPE html{gt}
{lt}html lang="en"{gt}
{lt}head{gt}
{lt}meta charset="utf-8"{gt}
{lt}meta name="viewport" content="width=device-width, initial-scale=1.0"{gt}
{lt}title{gt}ASTRA v439 // SOVEREIGN DATACENTER + DATABASE + AI DRIVER COMMAND{lt}/title{gt}
{lt}style{gt}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #040914; color: #e2e8f0; font-family: Calibri, sans-serif; padding: 12px; }}
  .topbar {{ display: flex; justify-content: space-between; align-items: center; background: #091326; border: 1px solid #00f0ff; border-radius: 6px; padding: 10px 14px; margin-bottom: 12px; }}
  .title {{ color: #00f0ff; font-size: 18px; font-weight: bold; letter-spacing: 0.6px; }}
  .badge {{ background: #064e3b; color: #4ade80; border: 1px solid #4ade80; border-radius: 4px; padding: 3px 8px; font-size: 12px; font-weight: bold; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 12px; }}
  .card {{ background: #081122; border: 1px solid #1e3a5f; border-radius: 6px; padding: 12px; }}
  .card h2 {{ color: #38bdf8; font-size: 15px; border-bottom: 1px solid #1e3a5f; padding-bottom: 6px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }}
  .port-row {{ display: flex; justify-content: space-between; align-items: center; background: #0d1930; border: 1px solid #1e293b; border-radius: 4px; padding: 6px 8px; margin-bottom: 5px; font-size: 13px; }}
  .btn {{ background: #0c4a6e; color: #e0f2fe; border: 1px solid #38bdf8; border-radius: 4px; padding: 4px 8px; cursor: pointer; font-family: Calibri, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; }}
  .btn-green {{ background: #065f46; border-color: #34d399; color: #ecfdf5; }}
  .btn-amber {{ background: #78350f; border-color: #f59e0b; color: #fef3c7; }}
  input, select {{ background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 6px 8px; font-family: Calibri, sans-serif; font-size: 13px; width: 100%; margin-bottom: 8px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 6px; }}
  th, td {{ border: 1px solid #1e293b; padding: 4px 6px; text-align: left; }}
  th {{ background: #0f172a; color: #38bdf8; }}
  pre {{ background: #020617; border: 1px solid #1e293b; border-radius: 4px; padding: 8px; font-size: 11px; color: #a7f3d0; max-height: 170px; overflow: auto; margin-top: 8px; }}
{lt}/style{gt}
{lt}/head{gt}
{lt}body{gt}
  {lt}div class="topbar"{gt}
    {lt}div{gt}
      {lt}div class="title"{gt}ASTRA v439 // DATACENTER + DATABASE + AI DRIVER COMMAND (:8365){lt}/div{gt}
      {lt}div id="meta-line" style="color:#94a3b8;font-size:12px;margin-top:2px;"{gt}Greensboro Node-01 // Connecting to fleet supervisor...{lt}/div{gt}
    {lt}/div{gt}
    {lt}div style="display:flex;gap:8px;align-items:center;"{gt}
      {lt}span id="heal-badge" class="badge"{gt}AUTO-HEAL ACTIVE{lt}/span{gt}
      {lt}button class="btn btn-green" onclick="healAll()"{gt}HEAL ALL PORTS{lt}/button{gt}
    {lt}/div{gt}
  {lt}/div{gt}

  {lt}div class="grid"{gt}
    {lt}div class="card"{gt}
      {lt}h2{gt}{lt}span{gt}1. DATACENTER 10-PORT MATRIX{lt}/span{gt}{lt}span id="port-summary" style="color:#4ade80;font-size:12px;"{gt}--/-- UP{lt}/span{gt}{lt}/h2{gt}
      {lt}div id="port-list"{gt}Loading port fleet...{lt}/div{gt}
    {lt}/div{gt}

    {lt}div class="card"{gt}
      {lt}h2{gt}{lt}span{gt}2. SQLITE WAL DATABASE ENGINE{lt}/span{gt}{lt}button class="btn btn-amber" onclick="checkpointDb()"{gt}WAL CHECKPOINT{lt}/button{gt}{lt}/h2{gt}
      {lt}div id="db-meta" style="color:#cbd5e1;font-size:12px;margin-bottom:6px;"{gt}Inspecting astra_v343_worlds.db...{lt}/div{gt}
      {lt}div id="db-tables"{gt}{lt}/div{gt}
      {lt}div style="margin-top:10px;"{gt}
        {lt}input id="sql-in" value="SELECT * FROM v427_mission_bus ORDER BY id DESC LIMIT 5"{gt}
        {lt}button class="btn" onclick="runSql()"{gt}EXECUTE SQL SELECT{lt}/button{gt}
        {lt}pre id="sql-out"{gt}Query output ready...{lt}/pre{gt}
      {lt}/div{gt}
    {lt}/div{gt}

    {lt}div class="card"{gt}
      {lt}h2{gt}{lt}span{gt}3. AI DRIVER CONSTRUCTOR &amp; LOADER{lt}/span{gt}{lt}span id="drv-count" style="color:#fbbf24;font-size:12px;"{gt}0 DRIVERS{lt}/span{gt}{lt}/h2{gt}
      {lt}input id="drv-name" placeholder="Driver name (e.g. ka_band_dsp, nvme_wal_io, unitree_vla)"{gt}
      {lt}select id="drv-type"{gt}
        {lt}option value="TELEMETRY_HAL"{gt}TELEMETRY_HAL (Orbital / RF / Sensor){lt}/option{gt}
        {lt}option value="WAL_STORAGE_ENGINE"{gt}WAL_STORAGE_ENGINE (SQLite / NVMe / Sync){lt}/option{gt}
        {lt}option value="MOE_KERNEL_BRIDGE"{gt}MOE_KERNEL_BRIDGE (7-Model LRU / C-ABI){lt}/option{gt}
        {lt}option value="FABRIC_NET_DRIVER"{gt}FABRIC_NET_DRIVER (NDFC / VXLAN / Mesh){lt}/option{gt}
      {lt}/select{gt}
      {lt}input id="drv-port" value="8355" placeholder="Target bind port (e.g. 8355)"{gt}
      {lt}button class="btn btn-green" style="width:100%;" onclick="buildDriver()"{gt}SYNTHESIZE + COMPILE + ACTIVATE AI DRIVER{lt}/button{gt}
      {lt}pre id="drv-out"{gt}Active drivers in mcp-servers/drivers/...{lt}/pre{gt}
    {lt}/div{gt}
  {lt}/div{gt}

{lt}script{gt}
  window.devicePixelRatio = 1.0;

  function refreshState(){{
    fetch("/api/v439/state")
      .then(function(r){{ return r.json(); }})
      .then(function(d){{
        document.getElementById("meta-line").textContent = d.node + " // " + d.ts + " // Restarts: " + d.heal.restarts + " // Last: " + d.heal.last_heal;
        var ports = d.ports || Array.of();
        var upCount = 0;
        var pHtml = "";
        ports.forEach(function(p){{
          if(p.online) upCount++;
          var stColor = p.online ? "#4ade80" : "#f87171";
          var stText = p.online ? ("ONLINE (PID " + p.pid + ")") : "OFFLINE";
          pHtml += "{lt}div class='port-row'{gt}" +
                   "{lt}div{gt}{lt}strong style='color:#38bdf8;'{gt}:" + p.port + "{lt}/strong{gt} " + p.role + " {lt}span style='color:" + stColor + ";font-weight:bold;margin-left:6px;'{gt}" + stText + "{lt}/span{gt}{lt}/div{gt}" +
                   "{lt}div style='display:flex;gap:5px;'{gt}" +
                   "{lt}a class='btn' href='http://localhost:" + p.port + "' target='_blank'{gt}OPEN{lt}/a{gt}" +
                   "{lt}button class='btn btn-amber' onclick='restartPort(" + p.port + ")'{gt}RELOAD{lt}/button{gt}" +
                   "{lt}/div{gt}{lt}/div{gt}";
        }});
        document.getElementById("port-list").innerHTML = pHtml;
        document.getElementById("port-summary").textContent = upCount + "/" + ports.length + " ONLINE";

        var db = d.db || {{}};
        document.getElementById("db-meta").textContent = "DB: " + db.size_kb + " KB | WAL Journal: " + db.wal_kb + " KB | Tables: " + (db.tables ? db.tables.length : 0);
        var tbls = db.tables || Array.of();
        var tHtml = "{lt}table{gt}{lt}tr{gt}{lt}th{gt}SQLite Table{lt}/th{gt}{lt}th{gt}Rows{lt}/th{gt}{lt}th{gt}Inspect{lt}/th{gt}{lt}/tr{gt}";
        tbls.forEach(function(t){{
          tHtml += "{lt}tr{gt}{lt}td{gt}" + t.name + "{lt}/td{gt}{lt}td{gt}" + t.rows + "{lt}/td{gt}{lt}td{gt}{lt}button class='btn' onclick=\\"quickSelect('" + t.name + "')\\"{gt}TOP 5{lt}/button{gt}{lt}/td{gt}{lt}/tr{gt}";
        }});
        tHtml += "{lt}/table{gt}";
        document.getElementById("db-tables").innerHTML = tHtml;

        var drvs = d.drivers || Array.of();
        document.getElementById("drv-count").textContent = drvs.length + " DRIVERS";
        var dLines = Array.of();
        drvs.forEach(function(item){{ dLines.push(item.name + " (" + item.size + " B)"); }});
        if(dLines.length > 0){{
          document.getElementById("drv-out").textContent = "Loaded Drivers:\\n" + dLines.join("\\n");
        }}
      }}).catch(function(){{}});
  }}

  function restartPort(p){{
    fetch("/api/v439/restart?port=" + p).then(function(){{ setTimeout(refreshState, 1200); }});
  }}

  function healAll(){{
    fetch("/api/v439/heal_all").then(function(){{ setTimeout(refreshState, 1500); }});
  }}

  function checkpointDb(){{
    fetch("/api/v439/db_checkpoint")
      .then(function(r){{ return r.json(); }})
      .then(function(d){{ document.getElementById("sql-out").textContent = "WAL Checkpoint: " + JSON.stringify(d); refreshState(); }});
  }}

  function quickSelect(tbl){{
    document.getElementById("sql-in").value = "SELECT * FROM [" + tbl + "] LIMIT 5";
    runSql();
  }}

  function runSql(){{
    var q = document.getElementById("sql-in").value;
    fetch("/api/v439/sql?q=" + encodeURIComponent(q))
      .then(function(r){{ return r.json(); }})
      .then(function(d){{ document.getElementById("sql-out").textContent = JSON.stringify(d, null, 2); }});
  }}

  function buildDriver(){{
    var n = document.getElementById("drv-name").value || "ka_band_dsp";
    var t = document.getElementById("drv-type").value;
    var p = document.getElementById("drv-port").value || "8355";
    fetch("/api/v439/build_driver?name=" + encodeURIComponent(n) + "&type=" + encodeURIComponent(t) + "&port=" + encodeURIComponent(p))
      .then(function(r){{ return r.json(); }})
      .then(function(d){{ document.getElementById("drv-out").textContent = JSON.stringify(d, null, 2); setTimeout(refreshState, 800); }});
  }}

  refreshState();
  setInterval(refreshState, 4000);
{lt}/script{gt}
{lt}/body{gt}
{lt}/html{gt}
"""

with open(html_path, "w", encoding="utf-8") as f:
    f.write(page)
print("BUILT:", html_path)
