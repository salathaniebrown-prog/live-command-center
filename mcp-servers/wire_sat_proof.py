from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"

for entry in ("mcp-servers/sat_proof_pulse.json", "mcp-servers/sat_proof_ledger.jsonl"):
    if entry not in gi.read_text():
        with gi.open("a") as f:
            f.write(entry + "\n")

mcp_p = base / "git_bash_mcp.py"
mcp_txt = mcp_p.read_text()
if "run_satellite_proof" not in mcp_txt:
    tool_code = '''
@mcp.tool()
def run_satellite_proof() -> dict:
    """Fetch live multi-constellation satellite catalogs + ISS/GOES telemetry and mint an HMAC-SHA256 cryptographic proof."""
    import json
    res = subprocess.run([str(BASE / "satellite_telemetry.sh")], capture_output=True, text=True, timeout=25)
    out_f = BASE / "sat_proof_pulse.json"
    return json.loads(out_f.read_text()) if out_f.exists() else {"ok": False, "err": res.stderr}
'''
    mcp_p.write_text(mcp_txt.replace('if __name__ == "__main__":', tool_code + '\nif __name__ == "__main__":'))

sup_p = base / "mesh_supervisor.sh"
sup_txt = sup_p.read_text()
if "satellite_telemetry.sh" not in sup_txt:
    sup_p.write_text(sup_txt.replace(
        '"$BASE/hyper_solar_telemetry.sh" >/dev/null 2>&1 || true',
        '"$BASE/hyper_solar_telemetry.sh" >/dev/null 2>&1 || true\n  "$BASE/satellite_telemetry.sh" >/dev/null 2>&1 || true'
    ))
print("SAT_PROOF_WIRED_OK")
