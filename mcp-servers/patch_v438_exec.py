import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
srv_path = os.path.join(base, "chronicles_v13_8355.py")

hook_code = """
# v438: Live GET /api/v13/run_template executor
def _v438_exec_template(qs):
    import urllib.parse, subprocess, json
    params = urllib.parse.parse_qs(qs)
    tid = (params.get("id") or [""])[0]
    wfd = os.path.expanduser("~/projects/GIT-BASH/custom_wfs")
    allowed = {
        "wf_01_autoheal_sweep": ("bash", os.path.join(wfd, "wf_01_autoheal_sweep.sh")),
        "wf_02_wal_atomic_backup": ("python3", os.path.join(wfd, "wf_02_wal_atomic_backup.py")),
        "wf_03_deepspace_ephemeris": ("python3", os.path.join(wfd, "wf_03_deepspace_ephemeris.py")),
        "wf_04_mission_bus_broadcast": ("python3", os.path.join(wfd, "wf_04_mission_bus_broadcast.py")),
        "wf_05_worlds_5of5_verify": ("python3", os.path.join(wfd, "wf_05_worlds_5of5_verify.py")),
        "wf_06_msp_sla_ledger": ("python3", os.path.join(wfd, "wf_06_msp_sla_ledger.py")),
        "wf_07_local_git_checkpoint": ("bash", os.path.join(wfd, "wf_07_local_git_checkpoint.sh")),
        "wf_08_chained_master_pipeline": ("bash", os.path.join(wfd, "wf_08_chained_master_pipeline.sh")),
    }
    if tid not in allowed:
        return json.dumps({"ok": False, "error": "unknown template"}).encode("utf-8")
    runner, script_path = allowed[tid]
    res = subprocess.run([runner, script_path], capture_output=True, text=True, timeout=15)
    out = (res.stdout or res.stderr or "OK").strip()[-240:]
    return json.dumps({"ok": res.returncode == 0, "id": tid, "output": out}).encode("utf-8")
"""

txt = open(srv_path, "r", encoding="utf-8").read()
if "_v438_exec_template" not in txt:
    txt = hook_code + "\n" + txt
    target = "def do_GET(self):"
    route_inject = """def do_GET(self):
        if self.path.startswith("/api/v13/run_template"):
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            body = _v438_exec_template(qs)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return"""
    txt = txt.replace(target, route_inject, 1)
    open(srv_path, "w", encoding="utf-8").write(txt)
    print("PATCHED SERVER:", srv_path)

js_path = os.path.join(base, "v436_template_deck.js")
js_code = """(function(){
  if(document.getElementById("v436-wf-deck")) return;

  var box = document.createElement("div");
  box.id = "v436-wf-deck";
  box.style.cssText = "position:fixed;top:68px;left:14px;z-index:99996;background:rgba(6,13,24,0.95);border:1px solid #10b981;border-radius:6px;color:#ecfdf5;font-family:Calibri,sans-serif;font-size:12px;padding:8px 10px;box-shadow:0 0 14px rgba(16,185,129,0.25);width:290px;";

  box.innerHTML = "<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(16,185,129,0.35);padding-bottom:4px;margin-bottom:6px;'>" +
                  "<strong style='color:#34d399;'>WORKFLOW TEMPLATES [v438 LIVE]</strong>" +
                  "<button id='v436-wf-min' style='background:#064e3b;color:#6ee7b7;border:1px solid #34d399;border-radius:3px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;padding:1px 6px;'>HIDE</button>" +
                  "</div>" +
                  "<div id='v436-wf-list' style='display:flex;flex-direction:column;gap:4px;max-height:240px;overflow-y:auto;'>Loading templates...</div>" +
                  "<div id='v436-wf-foot' style='margin-top:6px;padding-top:4px;border-top:1px solid rgba(16,185,129,0.25);display:flex;justify-content:space-between;align-items:center;gap:6px;'>" +
                  "<span id='v436-wf-status' style='color:#94a3b8;font-size:10px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:175px;'>Click any card to execute</span>" +
                  "<button id='v436-run-all' style='background:#059669;color:#ffffff;border:none;border-radius:4px;padding:3px 8px;cursor:pointer;font-family:Calibri,sans-serif;font-size:11px;font-weight:bold;'>RUN ALL</button>" +
                  "</div>";

  document.body.appendChild(box);

  var hidden = false;
  document.getElementById("v436-wf-min").onclick = function(){
    hidden = !hidden;
    document.getElementById("v436-wf-list").style.display = hidden ? "none" : "flex";
    document.getElementById("v436-wf-foot").style.display = hidden ? "none" : "flex";
    this.textContent = hidden ? "OPEN" : "HIDE";
  };

  function runTemplate(tid, label){
    var st = document.getElementById("v436-wf-status");
    st.textContent = "Running " + label + "...";
    st.style.color = "#fbbf24";
    fetch("http://localhost:8355/api/v13/run_template?id=" + encodeURIComponent(tid))
      .then(function(r){ return r.json(); })
      .then(function(res){
        st.textContent = res.ok ? ("OK: " + res.output) : ("ERR: " + res.output);
        st.style.color = res.ok ? "#4ade80" : "#f87171";
      })
      .catch(function(){
        st.textContent = "Exec failed (:8355)";
        st.style.color = "#f87171";
      });
  }

  document.getElementById("v436-run-all").onclick = function(){
    runTemplate("wf_08_chained_master_pipeline", "RUN ALL");
  };

  fetch("http://localhost:8355/v436_templates_manifest.json?t=" + Date.now())
    .then(function(r){ return r.json(); })
    .then(function(d){
      var items = (d && d.templates) ? d.templates : Array.of();
      var list = document.getElementById("v436-wf-list");
      list.innerHTML = "";
      items.forEach(function(t){
        var row = document.createElement("div");
        row.style.cssText = "background:rgba(15,23,42,0.88);border:1px solid rgba(52,211,153,0.3);border-radius:4px;padding:4px 6px;cursor:pointer;";
        row.innerHTML = "<div style='display:flex;justify-content:space-between;'><strong style='color:#6ee7b7;font-size:11px;'>" + t.title + "</strong><span style='color:#fbbf24;font-size:10px;'>[RUN] " + t.category + "</span></div>" +
                        "<div style='color:#cbd5e1;font-size:10px;'>" + t.desc + "</div>";
        row.onclick = function(){ runTemplate(t.id, t.title); };
        list.appendChild(row);
      });
    })
    .catch(function(){
      document.getElementById("v436-wf-list").textContent = "Manifest offline (:8355)";
    });
})();
"""
open(js_path, "w", encoding="utf-8").write(js_code)
print("UPDATED v436_template_deck.js WITH LIVE EXECUTION")
