from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Expose Bash Hyper-Solar runner as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
mcp_txt = mcp_p.read_text()
if "run_hyper_solar_pulse" not in mcp_txt:
    tool_code = '''
@mcp.tool()
def run_hyper_solar_pulse() -> dict:
    """Execute Bash hyper-solar telemetry script and return verified PV yield + SHA256 pulse."""
    import json
    res = subprocess.run([str(BASE / "hyper_solar_telemetry.sh")], capture_output=True, text=True, timeout=15)
    pulse_f = BASE / "hyper_solar_pulse.json"
    return json.loads(pulse_f.read_text()) if pulse_f.exists() else {"ok": False, "err": res.stderr}
'''
    mcp_p.write_text(mcp_txt.replace('if __name__ == "__main__":', tool_code + '\nif __name__ == "__main__":'))

# 2. Wire supervisor loop to pulse hyper_solar_telemetry.sh on every cycle
sup_p = base / "mesh_supervisor.sh"
sup_txt = sup_p.read_text()
if "hyper_solar_telemetry.sh" not in sup_txt:
    sup_p.write_text(sup_txt.replace(
        'python "$BASE/json_watchdog.py" >/dev/null 2>&1',
        '"$BASE/hyper_solar_telemetry.sh" >/dev/null 2>&1 || true\n  python "$BASE/json_watchdog.py" >/dev/null 2>&1'
    ))
print("HYPER_SOLAR_WIRED_OK")
