#!/data/data/com.termux/files/usr/bin/bash
DIR="$HOME/projects/GIT-BASH"
termux-wake-lock 2>/dev/null || true

while true; do
    if ! curl -sf http://localhost:8310/health >/dev/null || ! curl -sf http://localhost:8321/ >/dev/null; then
        bash "$DIR/mcp-servers/astra_boot.sh" >/dev/null 2>&1
    fi
    if ! pgrep -f "[e]lite_guard_tonight.sh" >/dev/null; then
        setsid bash "$DIR/mcp-servers/elite_guard_tonight.sh" >/dev/null 2>&1 < /dev/null &
    fi
    sleep 15
done
