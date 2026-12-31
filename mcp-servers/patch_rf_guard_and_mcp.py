from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
for item in ("mcp-servers/rf_known_baseline.json", "mcp-servers/rf_anomaly_alert.json"):
    if item not in gi.read_text():
        with gi.open("a") as f:
            f.write(item + "\n")

# 1. Expose scan_rf_proximity and check_rf_anomalies as MCP tools in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "scan_rf_proximity" not in gtxt:
    tools = '''
@mcp.tool()
def scan_rf_proximity() -> dict:
    """Sweep nearby Wi-Fi APs and kernel ARP LAN neighbors into signed 3D Greensboro RF radar coordinates."""
    from rf_proximity_radar import scan_rf_proximity as _scan
    return _scan()

@mcp.tool()
def check_rf_anomalies(send_gmail_alert: bool = False) -> dict:
    """Compare live RF radar blips against locked baseline; mints BFT Quorum + Ed25519 alert and optional Gmail notice on unknown devices."""
    from rf_anomaly_guard import evaluate_rf_anomalies
    return evaluate_rf_anomalies(auto_email=send_gmail_alert)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tools + '\nif __name__ == "__main__":'))

# 2. Wire GET /api/rf_guard into mesh_3d.py and overnight_autopilot.sh
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/rf_guard" not in mtxt:
    mtxt = mtxt.replace(
        "from rf_proximity_radar import scan_rf_proximity",
        "from rf_proximity_radar import scan_rf_proximity\nfrom rf_anomaly_guard import evaluate_rf_anomalies",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/rf_scan":',
        'if self.path == "/api/rf_guard": return self.send_raw(json.dumps(evaluate_rf_anomalies(False)).encode(), "application/json")\n        if self.path == "/api/rf_scan":',
    )
    m3d.write_text(mtxt)

auto_p = base / "overnight_autopilot.sh"
atxt = auto_p.read_text()
if "rf_anomaly_guard.py" not in atxt:
    atxt = atxt.replace(
        'python "$BASE/json_watchdog.py" >/dev/null 2>&1 || true',
        'python "$BASE/json_watchdog.py" >/dev/null 2>&1 || true\n  python "$BASE/rf_anomaly_guard.py" >/dev/null 2>&1 || true',
    )
    auto_p.write_text(atxt)

print("RF_GUARD_AND_MCP_TOOLS_PATCHED")
