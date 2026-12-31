#!/data/data/com.termux/files/usr/bin/bash
BASE="$HOME/projects/GIT-BASH/mcp-servers"
LOGS="$HOME/projects/GIT-BASH/logs"
mkdir -p "$LOGS"
while true; do
  pgrep -f "git_bash_mcp.py" >/dev/null || nohup python "$BASE/git_bash_mcp.py" >> "$LOGS/git_bash_mcp.log" 2>&1 &
  pgrep -f "mesh_3d.py" >/dev/null || nohup python "$BASE/mesh_3d.py" >> "$LOGS/mesh_3d.log" 2>&1 &
  sleep 4
done
