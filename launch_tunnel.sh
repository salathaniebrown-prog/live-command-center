#!/data/data/com.termux/files/usr/bin/bash
LOG="$HOME/live-command-center/state/tunnel.log"
mkdir -p "$(dirname "$LOG")"

if command -v tailscale >/dev/null 2>&1; then
  tailscale serve --bg 8152 >/dev/null 2>&1
  URL=$(tailscale status --json 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print('https://' + d.get('Self',{}).get('DNSName','').rstrip('.'))" 2>/dev/null)
  echo "TAILSCALE HTTPS: ${URL:-Check tailscale status}"
  exit 0
fi

if ! command -v cloudflared >/dev/null 2>&1; then
  pkg install -y cloudflared >/dev/null 2>&1
fi

if command -v cloudflared >/dev/null 2>&1; then
  pkill -f "cloudflared tunnel" 2>/dev/null || true
  nohup cloudflared tunnel --url 127.0.0.1:8152 > "$LOG" 2>&1 &
  for i in 1 2 3 4 5 6; do
    sleep 1
    URL=$(grep -oE 'https://[a-zA-Z0-9.-]+\.trycloudflare\.com' "$LOG" | head -n 1)
    if [ -n "$URL" ]; then
      echo "CLOUDFLARE HTTPS: $URL"
      exit 0
    fi
  done
  echo "Tunnel starting... check $LOG"
  exit 0
fi

echo "Install cloudflared or tailscale to enable HTTPS tunnel"
exit 1
