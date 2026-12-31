import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v453_sat_eagle_hud.js")

js_code = """(function(){
  if(document.getElementById("v453-eagle-card")) return;

  var card = document.createElement("div");
  card.id = "v453-eagle-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #00f0ff;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#e0f2fe;";

  card.innerHTML = "<h2 style='color:#00f0ff;font-size:15px;border-bottom:1px solid #164e63;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;'>" +
                   "<span>11. EAGLE EYES ORBITAL RADAR &amp; SATELLITE CONSTELLATION (GREENSBORO NODE-01)</span>" +
                   "<span id='v453-lock-badge' style='color:#4ade80;font-size:12px;'>RADAR LOCK: ACQUIRING...</span></h2>" +
                   "<div style='display:grid;grid-template-columns:230px 1fr;gap:12px;align-items:center;'>" +
                   "<div style='display:flex;flex-direction:column;align-items:center;background:#040b16;border:1px solid #1e3a5f;border-radius:6px;padding:8px;'>" +
                   "<canvas id='v453-radar-cv' width='200' height='200'></canvas>" +
                   "<div id='v453-beam-meta' style='color:#38bdf8;font-size:11px;margin-top:4px;text-align:center;'>AZ: -- | EL: -- | SNR: -- dB</div>" +
                   "</div>" +
                   "<div id='v453-sat-table' style='font-size:12px;'>Loading 6-satellite orbital ephemeris...</div>" +
                   "</div>";

  document.body.appendChild(card);

  var lockedId = "";
  window.__v453LockSat = function(id){
    lockedId = id;
    pollEagleEyes();
  };

  function drawRadar(sweepDeg, sats, activeId){
    var cv = document.getElementById("v453-radar-cv");
    if(!cv || !cv.getContext) return;
    var ctx = cv.getContext("2d");
    var w = 200, h = 200, cx = 100, cy = 100, rMax = 88;
    ctx.clearRect(0, 0, w, h);

    // Horizon & Elevation rings (0, 30, 60 deg)
    ctx.strokeStyle = "rgba(0, 240, 255, 0.25)";
    ctx.lineWidth = 1;
    Array.of(1.0, 0.66, 0.33).forEach(function(scale){
      ctx.beginPath();
      ctx.arc(cx, cy, rMax * scale, 0, Math.PI * 2);
      ctx.stroke();
    });

    // Crosshairs
    ctx.beginPath();
    ctx.moveTo(cx - rMax, cy); ctx.lineTo(cx + rMax, cy);
    ctx.moveTo(cx, cy - rMax); ctx.lineTo(cx, cy + rMax);
    ctx.stroke();

    // Sweeping Eagle Eyes radar beam
    var rad = (sweepDeg - 90) * Math.PI / 180;
    ctx.strokeStyle = "#00f0ff";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + rMax * Math.cos(rad), cy + rMax * Math.sin(rad));
    ctx.stroke();

    // Plot satellites
    sats.forEach(function(s){
      var dist = rMax * (1.0 - (Math.min(90, Math.max(0, Number(s.el_deg) || 0)) / 90.0));
      var theta = ((Number(s.az_deg) || 0) - 90) * Math.PI / 180;
      var sx = cx + dist * Math.cos(theta);
      var sy = cy + dist * Math.sin(theta);
      var isLock = (s.id === activeId);

      ctx.fillStyle = isLock ? "#fbbf24" : "#4ade80";
      ctx.beginPath();
      ctx.arc(sx, sy, isLock ? 5 : 3.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = isLock ? "#fde047" : "#bae6fd";
      ctx.font = "10px Calibri, sans-serif";
      ctx.fillText(s.id.split("-")[0], sx + 6, sy + 3);
    });
  }

  function pollEagleEyes(){
    var q = lockedId ? ("?lock=" + encodeURIComponent(lockedId)) : "";
    fetch("http://localhost:8365/api/v453/satellites" + q)
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d || !d.satellites) return;
        var lk = d.active_lock || {};
        document.getElementById("v453-lock-badge").textContent = "EAGLE EYES LOCK: " + lk.id + " (" + lk.status + ")";
        document.getElementById("v453-beam-meta").textContent = "AZ " + lk.az_deg + "° | EL " + lk.el_deg + "° | " + lk.snr_db + " dB SNR";

        drawRadar(d.radar_sweep_deg || 0, d.satellites, lk.id);

        var html = "<table style='width:100%;border-collapse:collapse;font-size:12px;'>" +
                   "<tr style='background:#0f172a;color:#38bdf8;'><th>Satellite</th><th>Orbit</th><th>Band</th><th>AZ / EL</th><th>Slant</th><th>SNR</th><th>Beam</th></tr>";
        d.satellites.forEach(function(s){
          var active = (s.id === lk.id);
          var rowBg = active ? "rgba(251,191,36,0.14)" : "transparent";
          html += "<tr style='background:" + rowBg + ";border-bottom:1px solid #1e293b;'>" +
                  "<td style='padding:4px;font-weight:bold;color:" + (active ? "#fbbf24" : "#f8fafc") + ";'>" + s.id + "</td>" +
                  "<td style='padding:4px;color:#94a3b8;'>" + s.orbit + "</td>" +
                  "<td style='padding:4px;color:#38bdf8;'>" + s.band + "</td>" +
                  "<td style='padding:4px;'>" + s.az_deg + "° / " + s.el_deg + "°</td>" +
                  "<td style='padding:4px;color:#cbd5e1;'>" + s.slant_km + " km</td>" +
                  "<td style='padding:4px;color:#4ade80;font-weight:bold;'>" + s.snr_db + " dB</td>" +
                  "<td style='padding:4px;'><button onclick=\\"window.__v453LockSat('" + s.id + "')\\" style='background:" + (active ? "#b45309" : "#0c4a6e") + ";color:#fff;border:1px solid #38bdf8;border-radius:3px;padding:2px 6px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;'>" + (active ? "LOCKED" : "LOCK") + "</button></td>" +
                  "</tr>";
        });
        html += "</table>";
        document.getElementById("v453-sat-table").innerHTML = html;
      }).catch(function(){});
  }

  pollEagleEyes();
  setInterval(pollEagleEyes, 1500);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v453_sat_eagle_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
for html_name in ("v439_dc_db_ai_cockpit.html", "chronicles_v13_8355.html"):
    p = os.path.join(base, html_name)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v453_sat_eagle_hud.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("MOUNTED v453 EAGLE EYES RADAR ON:", html_name)
