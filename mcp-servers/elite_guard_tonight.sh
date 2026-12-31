#!/data/data/com.termux/files/usr/bin/bash
DIR="$HOME/projects/GIT-BASH"
termux-wake-lock 2>/dev/null || true
python3 "$DIR/mcp-servers/forever_vault.py" save NIGHT_LOCK "Elite Model Self-Guard armed for overnight run" >/dev/null 2>&1

TICK=0
while true; do
    pgrep -f "[a]stra_forever.sh" >/dev/null || setsid bash "$DIR/mcp-servers/astra_forever.sh" >/dev/null 2>&1 < /dev/null &
    python3 "$DIR/mcp-servers/elite_model_guard.py" >/dev/null 2>&1
    TICK=$((TICK + 1))
    if [ $((TICK % 180)) -eq 0 ]; then
        python3 "$DIR/mcp-servers/forever_vault.py" save HOURLY_PULSE "Overnight self-guard active | 8310/8321 locked" >/dev/null 2>&1
    fi
    sleep 20
done
