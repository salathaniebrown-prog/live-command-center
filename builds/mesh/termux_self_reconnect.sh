#!/data/data/com.termux/files/usr/bin/bash
# Salathanie A.I — Termux Self-Reconnection & Offline Fallback Watchdog
set -u
LOG="$HOME/live-command-center/builds/mesh/reconnect.log"
TS=$(date '+%Y-%m-%d %H:%M:%S')

# 1. Verify local Universal Pilot (:8125)
if ! curl -sf --max-time 3 http://127.0.0.1:8125/api/pilot/status >/dev/null; then
  echo "[$TS] Pilot :8125 unresponsive -> restarting salathanie-pilot" >> "$LOG"
  pm2 restart salathanie-pilot >/dev/null 2>&1 || true
fi

# 2. Check uplink; if online verify tunnel, if offline stay cleanly in Sovereign Offline Mesh mode
if curl -sf --max-time 4 https://1.1.1.1 >/dev/null 2>&1; then
  TURL=$(grep -hoE "https://[a-zA-Z0-9.-]+\.trycloudflare\.com" ~/.pm2/logs/salathanie-tunnel-*.log 2>/dev/null | tail -n 1)
  if [ -n "$TURL" ]; then
    CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 6 "$TURL/mesh-hub")
    if [ "$CODE" != "200" ]; then
      echo "[$TS] Tunnel HTTP $CODE -> recycling salathanie-tunnel (HTTP/2)" >> "$LOG"
      pm2 restart salathanie-tunnel >/dev/null 2>&1 || true
    fi
  fi
else
  echo "[$TS] No WAN uplink -> holding Offline Sovereign Mesh & Wikipedia FTS5 on :8125" >> "$LOG"
fi
