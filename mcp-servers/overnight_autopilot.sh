#!/data/data/com.termux/files/usr/bin/bash
BASE="$HOME/projects/GIT-BASH/mcp-servers"
LOGS="$HOME/projects/GIT-BASH/logs"
STATE="$BASE/autopilot_overnight.json"
mkdir -p "$LOGS"

termux-wake-lock 2>/dev/null || true

start_if_found() {
  local label="$1" pattern="$2" cmd="$3"
  if ! pgrep -f "$pattern" >/dev/null 2>&1; then
    eval "nohup $cmd >> \"$LOGS/${label}.log\" 2>&1 </dev/null &"
  fi
}

CYCLE=0
while true; do
  CYCLE=$((CYCLE + 1))

  # 1. Core GIT-BASH MCP & 3D WebGL Mesh
  start_if_found "git_bash_mcp" "git_bash_mcp.py" "python \"$BASE/git_bash_mcp.py\""
  start_if_found "mesh_3d" "mesh_3d.py" "python \"$BASE/mesh_3d.py\""

  # 2. Auto-detect & keep Carbon, Astra, Alstra, Neon, and Hydrogen daemons alive
  for NODE in carbon astra alstra neon hydrogen; do
    for ROOT in "$HOME/projects" "$HOME/${NODE}-workspace" "$HOME/${NODE}-enterprise-core" "$HOME/$NODE"; do
      if [ -d "$ROOT" ]; then
        ENTRY=$(find "$ROOT" -maxdepth 3 -type f \( -name "*${NODE}*.py" -o -name "*${NODE}*.js" -o -name "*${NODE}*.sh" \) 2>/dev/null | head -n 1)
        if [ -n "$ENTRY" ] && ! pgrep -f "$ENTRY" >/dev/null 2>&1; then
          case "$ENTRY" in
            *.py) nohup python "$ENTRY" >> "$LOGS/${NODE}.log" 2>&1 </dev/null & ;;
            *.js) nohup node "$ENTRY" >> "$LOGS/${NODE}.log" 2>&1 </dev/null & ;;
            *.sh) nohup bash "$ENTRY" >> "$LOGS/${NODE}.log" 2>&1 </dev/null & ;;
          esac
        fi
      fi
    done
  done

  # 3. Telemetry, Watchdog, BFT Quorum & Omni-Artifact synthesis every cycle
  "$BASE/hyper_solar_telemetry.sh" >/dev/null 2>&1 || true
  "$BASE/satellite_telemetry.sh" >/dev/null 2>&1 || true
  python "$BASE/json_watchdog.py" >/dev/null 2>&1 || true
  python "$BASE/rf_anomaly_guard.py" >/dev/null 2>&1 || true
  python -c "import sys; sys.path.insert(0,'$BASE'); import kev_daily_diff; kev_daily_diff.run_kev_daily_diff(auto_email=True)" >/dev/null 2>&1 || true
  python "$BASE/mesh_quorum.py" >/dev/null 2>&1 || true
  python "$BASE/omni_artifact_forge.py" >/dev/null 2>&1 || true
  python "$BASE/vault_backup_sync.py" >/dev/null 2>&1 || true

  # 4. Write overnight autopilot heartbeat JSON
  python - "$CYCLE" "$STATE" << 'PY'
import json, subprocess, sys, time
from pathlib import Path
cyc, out = int(sys.argv[1]), Path(sys.argv[2])
nodes = ["carbon", "astra", "alstra", "neon", "hydrogen"]
status = {}
for n in nodes:
    r = subprocess.run(["pgrep", "-fa", n], capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if "overnight_autopilot" not in l and "pgrep" not in l]
    status[n] = {"running": bool(lines), "procs": len(lines)}
out.write_text(json.dumps({
    "mode": "OVERNIGHT_AUTOPILOT_LOCKED",
    "cycle": cyc,
    "epoch": int(time.time()),
    "local_time": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
    "wake_lock": True,
    "stack": status,
}, indent=2) + "\n")
PY


  HOUR_NOW=$(date +%H)
  TODAY_TAG=$(date +%Y%m%d)
  if [ "$HOUR_NOW" = "07" ] && [ ! -f "$LOGS/morning_${TODAY_TAG}.done" ]; then
    python -c "import sys; sys.path.insert(0,'$BASE'); import morning_report; morning_report.generate_morning_report(send_email=True)" >> "$LOGS/morning_report.log" 2>&1 && touch "$LOGS/morning_${TODAY_TAG}.done"
  fi


  HOUR_NOW=$(date +%H)
  TODAY_TAG=$(date +%Y%m%d)
  if [ "$HOUR_NOW" = "07" ] && [ ! -f "$LOGS/morning_${TODAY_TAG}.done" ]; then
    python -c "import sys; sys.path.insert(0,'$BASE'); import morning_report; morning_report.generate_morning_report(send_email=True)" >> "$LOGS/morning_report.log" 2>&1 && touch "$LOGS/morning_${TODAY_TAG}.done"
  fi

  sleep 15
done
