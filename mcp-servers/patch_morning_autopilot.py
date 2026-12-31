from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/morning_digest_report.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/morning_digest_report.json\n")

# 1. Wire morning_report.py into overnight_autopilot.sh (auto-fires at 07:00 AM local time)
auto_p = base / "overnight_autopilot.sh"
atxt = auto_p.read_text()
if "morning_report.py" not in atxt:
    hook = """
  HOUR_NOW=$(date +%H)
  TODAY_TAG=$(date +%Y%m%d)
  if [ "$HOUR_NOW" = "07" ] && [ ! -f "$LOGS/morning_${TODAY_TAG}.done" ]; then
    python -c "import sys; sys.path.insert(0,'$BASE'); import morning_report; morning_report.generate_morning_report(send_email=True)" >> "$LOGS/morning_report.log" 2>&1 && touch "$LOGS/morning_${TODAY_TAG}.done"
  fi
"""
    auto_p.write_text(atxt.replace("  sleep 15", hook + "\n  sleep 15"))

# 2. Add GET /api/morning_report to mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/morning_report" not in mtxt:
    mtxt = mtxt.replace(
        "from stack_doctor import run_full_doctor",
        "from stack_doctor import run_full_doctor\nfrom morning_report import generate_morning_report",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/doctor":',
        'if self.path == "/api/morning_report": return self.send_raw(json.dumps(generate_morning_report(False)).encode(), "application/json")\n        if self.path == "/api/doctor":',
    )
    m3d.write_text(mtxt)

print("MORNING_REPORT_AND_PORT_SYNC_PATCHED")
