import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")
if os.path.exists(sup_path):
    stxt = open(sup_path, "r", encoding="utf-8").read()
    if "8410" not in stxt:
        stxt = stxt.replace(
            '(8405, "AI RAM GOV+NDFC", "v448_ai_ram_governor_ndfc.py", "astra_v448_gov_8405.log", True),',
            '(8405, "AI RAM GOV+NDFC", "v448_ai_ram_governor_ndfc.py", "astra_v448_gov_8405.log", True),\n    (8410, "TERMUX SHIELD", "v449_termux_ai_survival.py", "astra_v449_surv_8410.log", True),'
        )
        open(sup_path, "w", encoding="utf-8").write(stxt)
        print("REGISTERED :8410 TERMUX SHIELD IN :8365 SUPERVISOR")

js_path = os.path.join(base, "v449_termux_survival_hud.js")
js_code = """(function(){
  if(document.getElementById("v449-surv-card")) return;

  var card = document.createElement("div");
  card.id = "v449-surv-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #f59e0b;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#fef3c7;";

  card.innerHTML = "<h2 style='color:#fbbf24;font-size:15px;border-bottom:1px solid #78350f;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;'>" +
                   "<span>8. TERMUX AI ANTI-CLOSE SHIELD &amp; ASTRA/ALSTRA PROCESS GUARD (:8410)</span>" +
                   "<button id='v449-shield-btn' style='background:#b45309;color:#ffffff;border:1px solid #fbbf24;border-radius:4px;padding:4px 9px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>LOCK &amp; SHIELD NOW</button></h2>" +
                   "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;'>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div id='v449-status' style='color:#4ade80;font-weight:bold;font-size:13px;margin-bottom:4px;'>Survival Score: --% | WakeLock: --</div>" +
                   "<div id='v449-tmux' style='color:#38bdf8;font-size:12px;margin-bottom:4px;'>tmux Guard: -- | Procs: --</div>" +
                   "<div id='v449-act' style='color:#cbd5e1;font-size:11px;'>Last Shield: --</div>" +
                   "</div>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#fbbf24;font-weight:bold;font-size:12px;margin-bottom:4px;'>TOP TERMUX PID MEMORY CONSUMERS (RSS MB)</div>" +
                   "<div id='v449-procs' style='font-size:11px;color:#e2e8f0;'>Scanning /proc...</div>" +
                   "</div></div>";

  document.body.appendChild(card);

  function pollShield(url){
    fetch(url || "http://localhost:8410/")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d) return;
        document.getElementById("v449-status").textContent = "Survival Score: " + d.survival_score + "% | WakeLock: " + d.wake_lock;
        document.getElementById("v449-tmux").textContent = "Guard: " + d.tmux_session + " | Active Procs: " + d.child_proc_count + "/" + d.safe_proc_ceiling + " | Alstra: " + (d.alstra_linked ? "LINKED" : "STANDBY");
        document.getElementById("v449-act").textContent = "Last Action: " + d.last_shield_action;

        var list = d.top_rss_procs || Array.of();
        var rows = "";
        list.forEach(function(p){
          rows += "<div style='display:flex;justify-content:space-between;border-bottom:1px solid #1e293b;padding:2px 0;'>" +
                  "<span>PID " + p.pid + " (" + p.cmd + ")</span><strong style='color:#fbbf24;'>" + p.rss_mb + " MB</strong></div>";
        });
        document.getElementById("v449-procs").innerHTML = rows || "No active PIDs";
      }).catch(function(){});
  }

  document.getElementById("v449-shield-btn").onclick = function(){
    pollShield("http://localhost:8410/shield");
  };

  pollShield();
  setInterval(function(){ pollShield(); }, 4000);
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)

tag = chr(60) + 'script src="v449_termux_survival_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v449_termux_survival_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v449 TERMUX SHIELD ON :8365 COCKPIT")

bashrc = os.path.expanduser("~/.bashrc")
btxt = open(bashrc, "r", encoding="utf-8").read() if os.path.exists(bashrc) else ""
if "v449_termux_ai_survival" not in btxt:
    snippet = """
# v449: Astra + Alstra Termux Anti-Close Auto-Wake & Guard Re-Attach
termux-wake-lock 2>/dev/null || true
if ! pgrep -f "[v]449_termux_ai_survival.py" >/dev/null 2>&1; then
  setsid python3 -u "$HOME/projects/GIT-BASH/mcp-servers/v449_termux_ai_survival.py" </dev/null >> "$PREFIX/tmp/astra_v449_surv_8410.log" 2>&1 &
fi
if [ -z "$TMUX" ] && command -v tmux >/dev/null 2>&1; then
  tmux has-session -t astra_elite_guard 2>/dev/null && tmux attach -t astra_elite_guard
fi
"""
    open(bashrc, "a", encoding="utf-8").write(snippet)
    print("ADDED v449 auto-wake & tmux re-attach to ~/.bashrc")
