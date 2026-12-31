#!/data/data/com.termux/files/usr/bin/bash
while true; do
  LD=$(awk '{print int($1)}' /proc/loadavg 2>/dev/null || echo 0)
  if [ "$LD" -ge 8 ]; then
    for PID in $(pgrep -f linker64); do
      renice -n 15 -p "$PID" >/dev/null 2>&1
    done
  fi
  sleep 4
done
