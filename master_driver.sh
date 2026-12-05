#!/data/data/com.termux/files/usr/bin/bash
set -u

BASE_DIR="$HOME/live-command-center"
DB_PATH="$BASE_DIR/ua_mesh_ledger.db"
MEM_DB="$BASE_DIR/super_agent_memory.db"
HEALTH_JSON="$BASE_DIR/driver_health.json"
HEAL_COUNT=0

serve_health() {
    while true; do
        socat TCP-LISTEN:8093,bind=127.0.0.1,reuseaddr,fork SYSTEM:'
            read -r req
            BODY=$(cat "'"$HEALTH_JSON"'" 2>/dev/null || echo "{\"driver\":\"BOOTING\"}")
            LEN=$(printf "%s" "$BODY" | wc -c)
            printf "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s" "$LEN" "$BODY"
        ' 2>/dev/null
        sleep 1
    done
}

serve_health &
PID_H=$!
trap 'kill $PID_H 2>/dev/null; exit 0' INT TERM

while true; do
    UTC_NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    MESH_OK="DOWN"; EDGE_OK="DOWN"; B8102_OK="DOWN"; B8182_OK="DOWN"; DB_OK="OK"

    curl -sf --max-time 3 http://127.0.0 >/dev/null 2>&1 && MESH_OK="UP"
    curl -sf --max-time 3 http://127.0.0 >/dev/null 2>&1 && EDGE_OK="UP"
    curl -sf --max-time 3 http://127.0.0 >/dev/null 2>&1 && B8102_OK="UP"
    curl -sf --max-time 3 http://127.0.0 >/dev/null 2>&1 && B8182_OK="UP"

    if [ "$MESH_OK" != "UP" ] || [ "$EDGE_OK" != "UP" ]; then
        HEAL_COUNT=$((HEAL_COUNT + 1))
        pm2 restart ua-sat-mesh >/dev/null 2>&1 || \
            pm2 start "$BASE_DIR/ua_sat_mesh.sh" --name "ua-sat-mesh" --interpreter bash >/dev/null 2>&1
    fi

    if [ "$B8102_OK" != "UP" ] || [ "$B8182_OK" != "UP" ]; then
        HEAL_COUNT=$((HEAL_COUNT + 1))
        pm2 restart super-agent-brain >/dev/null 2>&1 || \
            pm2 start "$BASE_DIR/super_agent_brain.sh" --name "super-agent-brain" --interpreter bash >/dev/null 2>&1
    fi

    if ! pm2 describe cloudflared-tunnel 2>/dev/null | grep -q "online"; then
        HEAL_COUNT=$((HEAL_COUNT + 1))
        pm2 restart cloudflared-tunnel >/dev/null 2>&1 || \
            pm2 start "$BASE_DIR/repair_tunnel.sh" --name "cloudflared-tunnel" --interpreter bash >/dev/null 2>&1
    fi

    for DBF in "$DB_PATH" "$MEM_DB"; do
        if [ -f "$DBF" ]; then
            CHECK=$(sqlite3 "$DBF" "PRAGMA quick_check;" 2>/dev/null || echo "CORRUPT")
            if [ "$CHECK" != "ok" ]; then
                DB_OK="REPAIRED"
                HEAL_COUNT=$((HEAL_COUNT + 1))
                mv "$DBF" "${DBF}.bak.$(date +%s)" 2>/dev/null || true
            fi
        fi
    done

    jq -n \
        --arg utc "$UTC_NOW" \
        --arg mesh "$MESH_OK" \
        --arg edge "$EDGE_OK" \
        --arg p8102 "$B8102_OK" \
        --arg p8182 "$B8182_OK" \
        --arg db "$DB_OK" \
        --argjson heals "$HEAL_COUNT" \
        '{
            driver: "ELITE_SELF_HEAL_V2",
            utc: $utc,
            ports: {
                mesh_8091: $mesh,
                ibm_edge_8092: $edge,
                driver_8093: "UP",
                brain_8102: $p8102,
                brain_8182: $p8182
            },
            ledger_integrity: $db,
            auto_heals_executed: $heals
        }' > "${HEALTH_JSON}.tmp" && mv "${HEALTH_JSON}.tmp" "$HEALTH_JSON"

    sleep 10
done
