#!/usr/bin/env bash
cd "$HOME/projects/GIT-BASH/mcp-servers" || exit 1
while true; do
  PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MALLOC_ARENA_MAX=1 PYTHONMALLOC=malloc \
  python3 "$HOME/projects/GIT-BASH/mcp-servers/server.py" >> "$HOME/projects/GIT-BASH/telemetry/dc_backend_multi.log" 2>&1
  sleep 1
done
