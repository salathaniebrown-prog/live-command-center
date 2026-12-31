from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
for item in ("mcp-servers/alstra_astra_roc_posture.json", "mcp-servers/cisa_kev_cache.json"):
    if item not in gi.read_text():
        with gi.open("a") as f:
            f.write(item + "\n")

# 1. Wire ROC & GitHub Actions Poller into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "alstra_astra_roc" not in mtxt:
    mtxt = mtxt.replace(
        "from gh_workflow_dispatch import dispatch_github_workflow",
        "from gh_workflow_dispatch import dispatch_github_workflow\nfrom alstra_astra_roc import run_defensive_hardening_audit\nfrom gh_actions_status import fetch_gh_actions_runs",
    )
    mtxt = mtxt.replace(
        '"rf_guard": evaluate_rf_anomalies(False),',
        '"rf_guard": evaluate_rf_anomalies(False),\n        "roc_posture": run_defensive_hardening_audit(),\n        "gh_ci": fetch_gh_actions_runs(),',
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/doctor":',
        'if self.path == "/api/roc": return self.send_raw(json.dumps(run_defensive_hardening_audit()).encode(), "application/json")\n        if self.path == "/api/gh_runs": return self.send_raw(json.dumps(fetch_gh_actions_runs()).encode(), "application/json")\n        if self.path == "/api/doctor":',
    )
    m3d.write_text(mtxt)

# 2. Add KEV/ROC pill & GH_CI dispatch button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="roc-pill"' not in htxt:
    htxt = htxt.replace(
        '<div class="pill" id="rf-pill" style="border-color:#00ff88;color:#00ff88">RF:CLEAR</div>',
        '<div class="pill" id="rf-pill" style="border-color:#00ff88;color:#00ff88">RF:CLEAR</div> <div class="pill" id="roc-pill" style="border-color:#00e5ff;color:#00e5ff">ROC:546_CTRL</div>',
    )
    htxt = htxt.replace(
        '<button id="rf-lk" style="border-color:#ff9100;color:#ff9100">RF_LOCK</button>',
        '<button id="rf-lk" style="border-color:#ff9100;color:#ff9100">RF_LOCK</button> <button id="roc-go" style="border-color:#00e5ff;color:#00e5ff">ROC_KEV</button> <button id="ci-go" style="border-color:#00ff88;color:#00ff88">GH_CI</button>',
    )
    html_p.write_text(htxt)

# 3. Wire ROC_KEV, GH_CI button, and ROC/KEV HUD pill updates in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "roc-go" not in jtxt:
    btns = """
document.getElementById('roc-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'ROC_AUDIT...';
  const r = await fetch('/api/roc');
  const j = await r.json();
  document.getElementById('tp').textContent = 'ALSTRA_ASTRA_ROC_546';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `KEV:${j.cisa_kev?.total_kev_cves ?? 0}`;
};
document.getElementById('ci-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'DISPATCH_CI...';
  const j = await api('/api/gh_dispatch', { target: 'ci' });
  document.getElementById('tp').textContent = 'GITHUB_ACTIONS_DISPATCH';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.ok ? 'CI_QUEUED' : 'CI_ERR';
};
"""
    jtxt = jtxt.replace("function draw()", btns + "\nfunction draw()")

    pill_upd = """
  if (md.roc_posture && md.roc_posture.cisa_kev) {
    const rp = document.getElementById('roc-pill');
    const kevCnt = md.roc_posture.cisa_kev.total_kev_cves || 0;
    const pct = md.roc_posture.inherited_controls?.compliance_pct || 100;
    rp.textContent = `ROC:${pct}%|KEV:${kevCnt}`;
  }
"""
    jtxt = jtxt.replace("  document.getElementById('sj').textContent", pill_upd + "\n  document.getElementById('sj').textContent")
    js_p.write_text(jtxt)

print("ROC_AND_GH_CI_HUD_PATCHED")
