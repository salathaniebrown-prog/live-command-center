from pathlib import Path

html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ASTRA // 3D COMMAND CENTER</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#040812;color:#e2eef8;font-family:monospace;font-size:11px;padding:8px;display:flex;flex-direction:column;gap:8px}
.bar,.box{background:#091324;border:1px solid #164e78;padding:8px}
.bar{display:flex;justify-content:space-between;align-items:center;border-color:#00f0ff}
.bar.alert{border-color:#ff2a85;background:#2b0818}
.main{display:grid;grid-template-columns:250px 300px 1fr 260px;gap:8px}
.bottom{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.hdr{color:#00f0ff;font-weight:bold;border-bottom:1px solid #164e78;padding-bottom:4px;margin-bottom:6px;display:flex;justify-content:space-between}
.row{display:flex;justify-content:space-between;align-items:center;padding:4px;border-bottom:1px solid #0e243d;cursor:pointer}
.wf-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.card{background:#050b16;border:1px solid #164e78;padding:6px;display:flex;flex-direction:column;gap:4px}
.out{background:#020408;color:#00ff9d;padding:4px;height:30px;overflow:hidden;font-size:10px}
button{background:transparent;border:1px solid #00f0ff;color:#00f0ff;padding:2px 6px;cursor:pointer;font-family:inherit;font-size:10px}
input{background:#020408;border:1px solid #164e78;color:#fff;padding:3px 5px;font-family:inherit;font-size:10px;min-width:0}
@media(max-width:960px){.main,.bottom,.wf-grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="bar" id="topBar">
  <div><b style="color:#00f0ff">ASTRA // 3D COMMAND [:8152]</b> <span id="alertTxt" style="color:#ff2a85;font-weight:bold"></span></div>
  <div style="display:flex;gap:8px;align-items:center">
    <span>NODES:<b id="nCnt" style="color:#00ff9d">--</b></span>
    <span>LOAD:<b id="sLoad" style="color:#00f0ff">--</b></span>
    <span>RAM:<b id="sMem" style="color:#ff2a85">--</b></span>
    <button style="border-color:#ff2a85;color:#ff2a85" onclick="post('/api/run_all',{})">RUN ALL</button>
  </div>
</div>
<div class="main">
  <div class="box">
    <div class="hdr"><span>ENDPOINT RADAR</span><span>HTTP+TCP</span></div>
    <div id="nodes"></div>
    <div style="display:flex;gap:3px;margin-top:6px">
      <input id="pName" placeholder="Name" style="width:55px">
      <input id="pTarget" placeholder="Port/path" style="flex:1">
      <button onclick="addPort()">+</button>
    </div>
  </div>
  <div class="box" style="text-align:center;position:relative">
    <div class="hdr"><span>3D HOLOGRAM CORE</span><span id="holoState">LIVE</span></div>
    <div id="nodePop" style="display:none;position:absolute;inset:28px 8px auto 8px;background:#040a18;border:1px solid #00f0ff;padding:6px;text-align:left;z-index:10">
      <div style="display:flex;justify-content:space-between"><b id="npTitle" style="color:#00f0ff">NODE</b><button onclick="closePop()">x</button></div>
      <div id="npMeta" style="color:#00ff9d;font-size:10px;margin:3px 0"></div>
      <pre id="npBody" style="background:#020408;padding:4px;height:60px;overflow:auto;font-size:9px;white-space:pre-wrap"></pre>
      <div style="display:flex;gap:4px;margin-top:4px"><button id="npOpen">OPEN</button><button id="npProbe">PROBE</button><button id="npKill">KILL</button></div>
    </div>
    <canvas id="holo" width="280" height="230" style="width:280px;height:230px"></canvas>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-top:4px;font-size:10px">
      <label><input type="checkbox" id="ovSat" checked>Sat</label>
      <input type="range" id="ovSpd" min="0" max="8" value="3" style="width:55px">
      <button id="micBtn" onclick="toggleMic()">MIC</button>
      <label style="border:1px solid #00f0ff;padding:1px 5px;cursor:pointer">IMG<input type="file" accept="image/*" style="display:none" onchange="uploadImg(this)"></label>
    </div>
  </div>
  <div class="box">
    <div class="hdr"><span>WORKFLOW MATRIX</span><span id="clk">--</span></div>
    <div class="wf-grid" id="wfs"></div>
    <div style="display:flex;gap:4px;margin-top:6px"><input id="wName" placeholder="Name" style="flex:1"><input id="wCmd" placeholder="Command" style="flex:1"><button onclick="addWf()">+ADD</button></div>
  </div>
  <div class="box">
    <div class="hdr"><span>GUARD &amp; CONSOLE</span><span>24/7</span></div>
    <div style="display:flex;flex-wrap:wrap;gap:3px;margin-bottom:5px;font-size:10px">
      <span>L&gt;</span><input id="tLoad" value="4.0" style="width:32px">
      <span>R&gt;</span><input id="tMem" value="85" style="width:32px">
      <span>T&gt;</span><input id="tTemp" value="75" style="width:32px">
      <button onclick="saveTh()">SET</button>
    </div>
    <div style="display:flex;gap:4px;margin-bottom:5px"><button onclick="execCmd('ps -ef | grep python')">PROCS</button><button onclick="execCmd('df -h ~')">DISK</button><button onclick="execCmd('uptime')">UPTIME</button></div>
    <pre id="cOut" class="out" style="height:85px;white-space:pre-wrap">Ready.</pre>
    <div style="display:flex;gap:4px;margin-top:4px"><input id="cIn" placeholder="Command..." style="flex:1"><button onclick="execCmd(document.getElementById('cIn').value)">RUN</button></div>
  </div>
</div>
<div class="bottom">
  <div class="box">
    <div class="hdr"><span>TELEMETRY CHART</span><span><b id="fStat" onclick="openForensic()" style="color:#00ff9d;cursor:pointer;text-decoration:underline">W:0</b> <button onclick="exportSnap()">EXPORT</button></span></div>
    <canvas id="chart" width="500" height="75" style="width:100%;height:75px;background:#020408"></canvas>
  </div>
  <div class="box">
    <div class="hdr"><span>PERSISTENT LEDGER</span><span>AUTO-SAVED</span></div>
    <div id="logs" style="color:#9cb6d1;line-height:1.4;font-size:10px"></div>
  </div>
</div>
<div id="forPop" style="display:none;position:fixed;inset:40px 8% 80px 8%;background:#040a18;border:1px solid #00ff9d;padding:10px;z-index:30;flex-direction:column">
  <div style="display:flex;justify-content:space-between;margin-bottom:6px"><b style="color:#00ff9d">FORENSIC AUDIT</b><button onclick="document.getElementById('forPop').style.display='none'">CLOSE</button></div>
  <div id="forHashes" style="color:#00f0ff;font-size:10px;margin-bottom:6px"></div>
  <div id="forList" style="flex:1;overflow-y:auto"></div>
</div>
"""
Path.home().joinpath("live-command-center/pc_ui.html").write_text(html, "utf-8")
print("[OK] Fix Block 1: HTML written")
