#!/usr/bin/env bash
set -euo pipefail
for M in dcim.status substation.status bim.status twin.status tandem.status infinite.scale; do
  echo "=== $M ==="
  curl -s -X POST "http://localhost:8355/rpc" -H "Content-Type: application/json" \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$M\",\"params\":{}}" | head -c 260
  echo ""
done
