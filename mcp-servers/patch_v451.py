import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8420" not in stxt:
        stxt = stxt.replace(
            '(8415, "EDGE+IBM+GITOPS", "v450_linux_edge_ibm_git.py", "astra_v450_edge_8415.log", True),',
            '(8415, "EDGE+IBM+GITOPS", "v450_linux_edge_ibm_git.py", "astra_v450_edge_8415.log", True),\n    (8420, "FRANCHISE SYNC", "v451_franchise_ibm_git_sync.py", "astra_v451_fran_8420.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8420 FRANCHISE SYNC IN :8365 SUPERVISOR")

js_path = os.path.join(base, "v451_franchise_hud.js")
js_code = """(function(){
  if(document.getElementById("v451-fran-card")) return;

  var card = document.createElement("div");
  card.id = "v451-fran-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #ffd166;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#fef9c3;";

  card.innerHTML = "<h2 style='color:#ffd166;font-size:15px;border-bottom:1px solid #713f12;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;'>" +
                   "<span>10. FRANCHISE IBM ASTRA DATA API + LOCAL BARE-METAL GIT MIRROR &amp; BUNDLE (:8420)</span>" +
                   "<button id='v451-sync-btn' style='background:#b45309;color:#ffffff;border:1px solid #ffd166;border-radius:4px;padding:4px 10px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>PUSH MIRROR &amp; BUNDLE NOW</button></h2>" +
                   "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;'>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div id='v451-ibm-line' style='color:#4ade80;font-weight:bold;font-size:13px;margin-bottom:4px;'>IBM Mode: -- | Collections: -- | Records: --</div>" +
                   "<div id='v451-git-line' style='color:#38bdf8;font-size:12px;margin-bottom:4px;'>Git Mirror: -- | Bundle: --</div>" +
                   "<div id='v451-ts-line' style='color:#94a3b8;font-size:11px;'>Last Franchise Checkpoint: --</div>" +
                   "</div>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#ffd166;font-weight:bold;font-size:12px;margin-bottom:4px;'>OPTIONAL IBM ASTRA DATA API CREDENTIALS (.env.astra)</div>" +
                   "<input id='v451-ep' placeholder='https://<db-id>-<region>.apps.astra.datastax.com' style='background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:4px;padding:5px 7px;font-family:Calibri,sans-serif;font-size:12px;width:100%;margin-bottom:5px;'>" +
                   "<input id='v451-tok' type='password' placeholder='AstraCS:...' style='background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:4px;padding:5px 7px;font-family:Calibri,sans-serif;font-size:12px;width:100%;margin-bottom:5px;'>" +
                   "<button id='v451-save-btn' style='background:#065f46;color:#ecfdf5;border:1px solid #34d399;border-radius:4px;padding:4px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;width:100%;'>SAVE CREDENTIALS &amp; SYNC CLOUD/EDGE</button>" +
                   "</div></div>";

  document.body.appendChild(card);

  function pollFranchise(url){
    fetch(url || "http://localhost:8420/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d) return;
        document.getElementById("v451-ibm-line").textContent = d.ibm_mode + " | " + d.ibm_status + " | Records: " + d.records_synced;
        document.getElementById("v451-git-line").textContent = "HEAD " + d.head_sha + " -> " + d.git_mirror_status + " | " + d.latest_bundle;
        document.getElementById("v451-ts-line").textContent = "Last Franchise Checkpoint: " + d.last_franchise_sync;
      }).catch(function(){});
  }

  document.getElementById("v451-sync-btn").onclick = function(){
    document.getElementById("v451-ts-line").textContent = "Pushing local edge-mirror & creating .bundle...";
    pollFranchise("http://localhost:8420/sync");
  };

  document.getElementById("v451-save-btn").onclick = function(){
    var ep = document.getElementById("v451-ep").value || "";
    var tok = document.getElementById("v451-tok").value || "";
    pollFranchise("http://localhost:8420/set_astra?endpoint=" + encodeURIComponent(ep) + "&token=" + encodeURIComponent(tok));
  };

  pollFranchise();
  setInterval(function(){ pollFranchise(); }, 6000);
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)

tag = chr(60) + 'script src="v451_franchise_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v451_franchise_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v451 FRANCHISE DECK ON :8365 COCKPIT")
