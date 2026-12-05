#!/data/data/com.termux/files/usr/bin/bash
set -u

pkill -f "cloudflared" 2>/dev/null || true
sleep 1

if command -v cloudflared >/dev/null 2>&1; then
    if [ -f "$HOME/.cloudflared/config.yml" ]; then
        exec cloudflared tunnel --config "$HOME/.cloudflared/config.yml" run
    else
        exec cloudflared tunnel --url http://127.0.0.1:8092 --no-autoupdate
    fi
else
    echo "[WARN] cloudflared binary not found; keeping local bridge active on 127.0.0.1:8092"
    while true; do sleep 60; done
fi
