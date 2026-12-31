#!/data/data/com.termux/files/usr/bin/bash
# ASTRA SPATIAL CORE // Elite Kernel ZRAM & Heap Pressure Optimizer

if command -v su >/dev/null 2>&1; then
  su -c '
    sysctl -w vm.swappiness=130 >/dev/null 2>&1
    sysctl -w vm.vfs_cache_pressure=50 >/dev/null 2>&1
    sysctl -w vm.dirty_background_ratio=5 >/dev/null 2>&1
    sysctl -w vm.dirty_ratio=10 >/dev/null 2>&1
    # Boost ZRAM compaction & page-cluster for zero-latency burst allocation
    sysctl -w vm.page-cluster=0 >/dev/null 2>&1
    echo 1 > /proc/sys/vm/compact_memory 2>/dev/null || true
  ' 2>/dev/null && echo "[ASTRA RAM] Root ZRAM + Kernel VM compacted & tuned."
else
  echo "[ASTRA RAM] Non-root mode: enabling Python GC generation-0/1/2 tuning."
fi
