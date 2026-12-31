#!/data/data/com.termux/files/usr/bin/bash
# ASTRA SPATIAL CORE // Self-Healing Connection & RAM Pressure Supervisor

LOG_FILE="$PREFIX/tmp/astra_watchdog.log"
BOOT_SCRIPT="$HOME/projects/GIT-BASH/mcp-servers/astra_boot.sh"
RAM_TURBO="$HOME/projects/GIT-BASH/mcp-servers/astra_ram_turbo.sh"

termux-wake-lock 2>/dev/null || true

if command -v su >/dev/null 2>&1; then
  su -c "device_config set_sync_disabled_for_tests persistent; device_config put activity_manager max_phantom_processes 2147483647" 2>/dev/null || true
fi

echo "[$(date '+%H:%M:%S')] ASTRA Resilience + RAM Watchdog active." >> "$LOG_FILE"

while true; do
  # 1. Check /proc/meminfo for RAM pressure (>85% used -> trigger compaction)
  MEM_USED_PCT=$(awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{if(t>0) printf "%d", ((t-a)*100)/t; else print 0}' /proc/meminfo 2>/dev/null)
  if [ "${MEM_USED_PCT:-0}" -ge 85 ] && [ -x "$RAM_TURBO" ]; then
    echo "[$(date '+%H:%M:%S')] RAM pressure ${MEM_USED_PCT}% — compacting ZRAM/heap..." >> "$LOG_FILE"
    bash "$RAM_TURBO" >> "$LOG_FILE" 2>&1
  fi

  # 2. Check :8321 health and heal stack if unreachable
  if ! curl -s --max-time 2 http://127.0.0 >/dev/null 2>&1; then
    echo "[$(date '+%H:%M:%S')] :8321 unreachable — healing stack..." >> "$LOG_FILE"
    termux-wake-lock 2>/dev/null || true
    bash "$BOOT_SCRIPT" >> "$LOG_FILE" 2>&1 &
    sleep 6
  fi
  sleep 4
done
