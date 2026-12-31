#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
  echo "[1/3] Installing Docker Engine & Compose plugin on Raspberry Pi 5..."
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
fi

if ! ls ./kiwix/*.zim >/dev/null 2>&1; then
  echo "[2/3] Fetching compact Offline Wikipedia ZIM into ./kiwix/..."
  python3 ../../offline_wiki_rag.py --download-zim simple_mini
  mv -f "$HOME/kiwix/"*.zim ./kiwix/ 2>/dev/null || true
fi

echo "[3/3] Launching Kiwix (:8080), Kolibri Classroom (:8088), and Salathanie Core (:8125)..."
docker compose up -d --build
echo "[OK] Pi 5 Stack Live:"
echo "  - Salathanie Pilot / Mesh / iPad Studio / Scrintal : http://$(hostname -I | awk '{print $1}'):8125"
echo "  - Offline Wikipedia (Kiwix)                        : http://$(hostname -I | awk '{print $1}'):8080"
echo "  - Kolibri Offline Classroom                        : http://$(hostname -I | awk '{print $1}'):8088"
echo "  - Optional HTTPS Tunnel (for iPad Camera/Mic)      : docker compose --profile tunnel up -d"
