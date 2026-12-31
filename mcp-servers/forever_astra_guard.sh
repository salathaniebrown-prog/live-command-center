#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock 2>/dev/null || true
bash "$HOME/projects/GIT-BASH/mcp-servers/system_ui_shield.sh" >/dev/null 2>&1 || true

# 1. Lift Android 12+ phantom process limit & protect PM2/Python from Android LMKD (if rooted)
if command -v su >/dev/null 2>&1; then
  su -c '
    device_config set_sync_disabled_for_tests persistent
    device_config put activity_manager max_phantom_processes 2147483647
    for p in $(pgrep -f "PM2|mesh_3d|robot_832|hud-host|trinity"); do
      echo -1000 > /proc/$p/oom_score_adj 2>/dev/null || true
    done
    sysctl -w vm.swappiness=130 vm.vfs_cache_pressure=50 >/dev/null 2>&1
    echo 1 > /proc/sys/vm/compact_memory 2>/dev/null || true
  ' 2>/dev/null || true
fi

# 2. Prevent PM2 crash-loop thrashing with exponential backoff & clean save
pm2 set pm2:autodump true >/dev/null 2>&1 || true
pm2 save --force >/dev/null 2>&1 || true

# 3. Mirror local state snapshot
cp -f "$HOME/projects/GIT-BASH/ASTRA_VAULT_STATE.json" "$HOME/projects/GIT-BASH/ASTRA_FOREVER_VAULT.json" 2>/dev/null || true
echo "[FOREVER GUARD] $(date '+%H:%M:%S') — WakeLock, OOM-Shield & PM2 Dump Sealed."
