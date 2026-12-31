#!/data/data/com.termux/files/usr/bin/bash
set -e
SCRIPT="$1"
PATTERN="$2"
LOGFILE="$3"

python3 -m py_compile "$SCRIPT"
PORT_NUM=$(grep -oE "PORT\s*=\s*[0-9]+" "$SCRIPT" | head -n 1 | grep -oE "[0-9]+" || true)
if [ -n "$PORT_NUM" ]; then
  fuser -k "${PORT_NUM}/tcp" 2>/dev/null || true
fi
for PID in $(pgrep -f "$PATTERN" 2>/dev/null || true); do
  if [ "$PID" != "$$" ] && [ "$PID" != "$PPID" ]; then
    kill -TERM "$PID" 2>/dev/null || true
  fi
done
sleep 1
nohup python3 "$SCRIPT" > "$LOGFILE" 2>&1 < /dev/null &
echo "RELAUNCHED_OK -> $SCRIPT (PID $!)"
