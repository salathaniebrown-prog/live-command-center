#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock 2>/dev/null || true

if command -v su >/dev/null 2>&1; then
  su -c '
    # 1. Whitelist Termux from Android Doze & App Standby
    dumpsys deviceidle whitelist +com.termux
    cmd appops set com.termux RUN_IN_BACKGROUND allow
    cmd appops set com.termux RUN_ANY_IN_BACKGROUND allow
    cmd appops set com.termux WAKE_LOCK allow
    am set-inactive com.termux false 2>/dev/null || true

    # 2. Disable System UI Phantom Process Killer & Cached App Freezer
    device_config set_sync_disabled_for_tests persistent
    device_config put activity_manager max_phantom_processes 2147483647
    device_config put activity_manager use_freezer false

    # 3. Lock PM2 & Python server PIDs against Android LMKD
    for p in $(pgrep -f "PM2|mesh_3d|robot_832|hud-host|trinity"); do
      echo -1000 > /proc/$p/oom_score_adj 2>/dev/null || true
    done
  ' 2>/dev/null && echo "[SYSTEM UI SHIELD] Termux whitelisted & phantom killer disabled."
else
  echo "[SYSTEM UI SHIELD] Non-root: wake-lock active. Run ADB once if needed."
fi
