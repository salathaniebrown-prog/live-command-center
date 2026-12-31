#!/usr/bin/env bash
set -euo pipefail

MIN_FREE_KB=$((1536 * 1024))
FREE_KB=$(df -Pk "$HOME" | awk 'NR==2 {print $4}')

if [ "${FREE_KB:-0}" -lt "$MIN_FREE_KB" ]; then
  rm -rf "$HOME/projects/GIT-BASH/telemetry/releases/"*.bundle \
         "$HOME/projects/GIT-BASH/telemetry/"*.log.1 \
         "$HOME/.cache/pip" \
         "$HOME/.cache/uv" \
         "$PREFIX/var/cache/apt/archives/"*.deb 2>/dev/null || true
  find "$HOME/projects/GIT-BASH/mcp-servers" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
  echo "RECLAIMED: free disk was $((FREE_KB / 1024)) MB (< 1536 MB)"
else
  echo "OK: $((FREE_KB / 1024)) MB free (>= 1536 MB)"
fi
