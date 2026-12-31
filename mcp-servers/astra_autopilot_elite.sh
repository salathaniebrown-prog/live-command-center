#!/data/data/com.termux/files/usr/bin/bash
DIR="$HOME/projects/GIT-BASH"
VAULT="$DIR/.json_vault"
mkdir -p "$VAULT"

command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock 2>/dev/null || true

while true; do
  # 1. Self-heal core daemons if any dropped
  pgrep -x sshd >/dev/null || sshd 2>/dev/null || true
  pgrep -f mcp_8310_bridge.py >/dev/null || nohup python3 "$DIR/mcp-servers/mcp_8310_bridge.py" >"$VAULT/mcp_8310.log" 2>&1 &
  pgrep -f astra_8088_router.py >/dev/null || nohup python3 "$DIR/mcp-servers/astra_8088_router.py" >"$VAULT/router_8088.log" 2>&1 &
  pgrep -f astra_8501_pulse.py >/dev/null || nohup python3 "$DIR/mcp-servers/astra_8501_pulse.py" >"$VAULT/pulse_8501.log" 2>&1 &
  pgrep -f git_bash_mcp.py >/dev/null || (cd "$DIR" && nohup python3 "$DIR/mcp-servers/git_bash_mcp.py" >"$VAULT/hud_8321.log" 2>&1 &)

  # 2. Keep CPU load & RAM cool while idle on break
  LD=$(awk '{print int($1)}' /proc/loadavg 2>/dev/null || echo 0)
  if [ "$LD" -ge 8 ]; then
    for PID in $(pgrep -f linker64); do
      renice -n 15 -p "$PID" >/dev/null 2>&1
    done
  fi

  # 3. Write signed autopilot heartbeat into .json_vault
  TS=$(date +%s)
  printf '{"mode":"AUTOPILOT_ELITE","status":"LOCKED","load_int":%s,"ts":%s}\n' "$LD" "$TS" > "$VAULT/autopilot_elite_state.json"

  sleep 10
done
