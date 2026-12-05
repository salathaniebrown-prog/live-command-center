#!/data/data/com.termux/files/usr/bin/bash
for P in 8091 8092 8093 8102 8182; do
    URL="http://127.0.0.1:${P}/"
    echo "=== PORT ${P} ==="
    curl -sS --max-time 3 "$URL" | jq -c '{seq_id, driver, agent, trust_state, region: (.telemetry.region // .grid_enhancement_payload.region // "N/A")}' 2>/dev/null || echo "OFFLINE"
done
