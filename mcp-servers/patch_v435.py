import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v435_deepspace_hud.js")

js_code = """(function(){
  if(document.getElementById("v435-dsn-strip")) return;
  var strip = document.createElement("div");
  strip.id = "v435-dsn-strip";
  strip.style.cssText = "position:fixed;top:28px;right:14px;z-index:99997;background:rgba(6,15,28,0.94);border:1px solid #a855f7;border-radius:6px;color:#f3e8ff;font-family:Calibri,sans-serif;font-size:11px;padding:6px 10px;box-shadow:0 0 12px rgba(168,85,247,0.28);min-width:240px;";
  strip.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;'><strong style='color:#c084fc;'>DEEPSPACE KA-BAND [v435]</strong><span id='v435-snr' style='color:#4ade80;font-weight:bold;'>-- dB</span></div>" +
                    "<div id='v435-dsn' style='color:#38bdf8;font-weight:bold;'>LOCKING DSN...</div>" +
                    "<div id='v435-doppler' style='color:#cbd5e1;margin-top:2px;'>GSO AZ/EL: -- // DOPPLER: -- kHz</div>";
  document.body.appendChild(strip);

  function refreshDsn(){
    fetch("http://localhost:8355/greensboro_24h_passes.json?t=" + Date.now())
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d || !d.active_dsn) return;
        var snr = document.getElementById("v435-snr");
        var dsn = document.getElementById("v435-dsn");
        var dop = document.getElementById("v435-doppler");
        if(snr) snr.textContent = d.snr_db + " dB SNR";
        if(dsn) dsn.textContent = d.active_dsn + " -> " + d.target;
        if(dop) dop.textContent = "AZ " + d.azimuth_deg + "° | EL " + d.elevation_deg + "° | Δf " + d.ka_doppler_khz + " kHz | DTN:" + d.dtn_bundles;
      }).catch(function(){});
  }
  refreshDsn();
  setInterval(refreshDsn, 5000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v435_deepspace_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
for target in ("chronicles_v13_8355.html", "hypermesh_8325.html"):
    p = os.path.join(base, target)
    if os.path.exists(p):
        txt = open(p, "r", encoding="utf-8").read()
        if "v435_deepspace_hud.js" not in txt:
            if chr(60) + "/body" + chr(62) in txt:
                txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
            else:
                txt += "\n" + tag
            open(p, "w", encoding="utf-8").write(txt)
            print("MOUNTED v435 ON:", target)

guard = os.path.expanduser("~/astra_elite_overnight_guard.sh")
if os.path.exists(guard):
    gtxt = open(guard, "r", encoding="utf-8").read()
    if "v435_deepspace_bridge.py" not in gtxt:
        hook = "\n# v435: Deep Space DSN & Greensboro Ka-Band Doppler telemetry bridge\nif ! pgrep -f \"[v]435_deepspace_bridge.py\" >/dev/null 2>&1; then\n  setsid python3 -u \"$HOME/projects/GIT-BASH/mcp-servers/v435_deepspace_bridge.py\" </dev/null >> \"$PREFIX/tmp/astra_v435_deepspace.log\" 2>&1 &\nfi\n"
        open(guard, "a", encoding="utf-8").write(hook)
        print("REGISTERED v435_deepspace_bridge.py in overnight guard")
