#!/usr/bin/env bash
set -euo pipefail
export CC_DOMAIN="nexus-brown.com"
export TARGET_USER="SalathanielBrown"
export APP_DIR="/home/${TARGET_USER}/live-command-center"

sudo mkdir -p "${APP_DIR}/public" "${APP_DIR}/routes"
sudo tee "${APP_DIR}/.env" > /dev/null <<EENV
NODE_ENV=production
PORT=3000
SPINWHEEL_SECRET_KEY=sk_test_51Pla7h4n13lBr0wnM0ckK3yV4l1dAt10n2026
EENV

sudo tee "${APP_DIR}/crypto_pipeline.py" > /dev/null <<'EPY'
import os, json, requests
def fetch_telemetry():
 try: btc = requests.get("https://coinbase.com", timeout=10).json()["data"]["amount"]
 except: btc = "0.00"
 try: eth = requests.get("https://coinbase.com", timeout=10).json()["data"]["amount"]
 except: eth = "0.00"
 with open("/home/SalathanielBrown/live-command-center/public/airdrop_data.json", "w") as f:
 json.dump({"status": "LIVE", "market_feed": {"btc_usd": btc, "eth_usd": eth}}, f, indent=4)
if __name__ == "__main__": fetch_telemetry()
EPY

sudo tee /etc/nginx/sites-available/live-command-center > /dev/null <<EONX
server {
 listen 80;
 server_name nexus-brown.com ://nexus-brown.com;
 location /public/ { alias ${APP_DIR}/public/; }
 location / {
 proxy_pass http://127.0.0.1:19000;
 proxy_http_version 1.1;
 proxy_set_header Upgrade \$http_upgrade;
 proxy_set_header Connection "upgrade";
 proxy_set_header Host \$host;
 }
}
EONX

sudo ln -sf /etc/nginx/sites-available/live-command-center /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx
python3 "${APP_DIR}/crypto_pipeline.py"
echo "✅ Complete: Server configurations applied locally."
