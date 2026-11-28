#!/usr/bin/env bash
# ==================================================================
# ⚡ NEXUS-BROWN A.I. SUPERCOMPUTER CHRONICLES - MASTER BOOT ENGINE ⚡
# ==================================================================
set -euo pipefail

export PORT=3000
export TELEMETRY_TOKEN="sk_test_51Pla7h4n13lBr0wnM0ckK3yV4l1dAt10n2026"
export TARGET_MODEL="god-qwen:latest"

echo "⚡ [BOOT ENGINE] Initializing PX20 Chronicles Core Infrastructure..."

# 1. Verify Ollama Server availability
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "⚠️ [BOOT ENGINE] Ollama background daemon is sleeping. Launching process..."
    ollama serve > /dev/null 2>&1 &
    sleep 3
fi

# 2. Confirm custom intelligence layer synchronization
echo "🧠 [BOOT ENGINE] Checking model integrity for: ${TARGET_MODEL}..."
if ! ollama list | grep -q "${TARGET_MODEL}"; then
    echo "❌ [BOOT ENGINE] Error: ${TARGET_MODEL} not detected in local database library."
    exit 1
fi

echo "✅ [BOOT ENGINE] Alignment verified. Handoff to Unified Core Daemon..."
echo "=================================================================="

# 3. Fire up the complete V2 Core Orchestrator
cd ~/live-command-center
python3 px20_core_v2.py
