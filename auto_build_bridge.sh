#!/usr/bin/env bash
set -euo pipefail

echo "⚡ [AUTO-CACHE] Purging temporary build & package caches..."
rm -rf ~/.cache/pip ~/.cargo /data/data/com.termux/files/usr/tmp/* 2>/dev/null || true
mkdir -p "$PREFIX/var/cache/apt/archives/partial"
pkg clean 2>/dev/null || true

echo "🧠 [BUILD ENGINE] Verifying prebuilt build dependencies & pymavlink..."
if ! python3 -c "import pymavlink" 2>/dev/null; then
    pkg install -y python-lxml cython
    pip install --no-cache-dir --no-build-isolation pymavlink
fi

echo "✅ [READY] Disk Free: $(df -h /data | awk 'NR==2 {print $4}') | Launching MAVLink Bridge..."
export MAVLINK_ENDPOINT="${MAVLINK_ENDPOINT:-udp:127.0.0.1:14550}"

cd ~/live-command-center
while true; do
    python3 bridges/px4-mavlink-bridge.py || echo "⚠️ Bridge disconnected. Restarting in 2s..."
    sleep 2
done
