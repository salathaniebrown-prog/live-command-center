from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
for item in ("mcp-servers/kev_seen_cves.json", "mcp-servers/kev_daily_diff_report.json"):
    if item not in gi.read_text():
        with gi.open("a") as f:
            f.write(item + "\n")

# 1. Wire GET /api/kev_diff into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/kev_diff" not in mtxt:
    mtxt = mtxt.replace(
        "from kev_inspector import query_cisa_kev",
        "from kev_inspector import query_cisa_kev\nfrom kev_daily_diff import run_kev_daily_diff",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/roc":',
        'if self.path == "/api/kev_diff": return self.send_raw(json.dumps(run_kev_daily_diff(False)).encode(), "application/json")\n        if self.path == "/api/roc":',
    )
    m3d.write_text(mtxt)

# 2. Add KEV_FIND input + button to hud_3d.html
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="kev-q"' not in htxt:
    htxt = htxt.replace(
        '<button id="shd-tg" style="border-color:#00ff9d;color:#00ff9d">SHIELD:ON</button>',
        '<button id="shd-tg" style="border-color:#00ff9d;color:#00ff9d">SHIELD:ON</button> <input id="kev-q" style="width:95px" placeholder="CVE/Vendor..."> <button id="kev-go" style="border-color:#ff2a55;color:#ff2a55">KEV_FIND</button>',
    )
    html_p.write_text(htxt)

# 3. Wire KEV_FIND button in hud.js
js_p = base / "hud.js"
jtxt = js_p.read_text()
if "kev-go" not in jtxt:
    kev_js = """
document.getElementById('kev-go').onclick = async () => {
  const st = document.getElementById('st'), q = document.getElementById('kev-q').value.trim();
  st.textContent = 'KEV_SEARCH...';
  const j = await api('/api/kev_search', { query: q, ransomware_only: false, limit: 8 });
  document.getElementById('tp').textContent = `CISA_KEV:${q || 'LATEST'}`;
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `KEV_${j.match_count ?? 0}_HITS`;
};
"""
    jtxt = jtxt.replace("function draw()", kev_js + "\nfunction draw()")
    js_p.write_text(jtxt)

# 4. Expose check_kev_daily_diff in git_bash_mcp.py & hook into overnight_autopilot.sh
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "check_kev_daily_diff" not in gtxt:
    tool = '''
@mcp.tool()
def check_kev_daily_diff(send_gmail_alert: bool = False) -> dict:
    """Check for newly added CISA KEV advisories since baseline and optionally email a signed alert to Gmail."""
    from kev_daily_diff import run_kev_daily_diff
    return run_kev_daily_diff(auto_email=send_gmail_alert)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

auto_p = base / "overnight_autopilot.sh"
atxt = auto_p.read_text()
if "kev_daily_diff.py" not in atxt:
    atxt = atxt.replace(
        'python "$BASE/rf_anomaly_guard.py" >/dev/null 2>&1 || true',
        'python "$BASE/rf_anomaly_guard.py" >/dev/null 2>&1 || true\n  python -c "import sys; sys.path.insert(0,\'$BASE\'); import kev_daily_diff; kev_daily_diff.run_kev_daily_diff(auto_email=True)" >/dev/null 2>&1 || true',
    )
    auto_p.write_text(atxt)

print("KEV_HUD_SEARCH_AND_DAILY_DIFF_PATCHED")
