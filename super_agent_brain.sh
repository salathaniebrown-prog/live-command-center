#!/data/data/com.termux/files/usr/bin/bash
set -u

BASE_DIR="$HOME/live-command-center"
MEM_DB="$BASE_DIR/super_agent_memory.db"
STATE_JSON="$BASE_DIR/super_agent_state.json"
MESH_JSON="$BASE_DIR/latest_mesh_packet.json"
EDGE_JSON="$BASE_DIR/latest_ibm_edge_envelope.json"
DRIVER_JSON="$BASE_DIR/driver_health.json"

# Initialize Persistent Memory SQLite Store
sqlite3 "$MEM_DB" "
CREATE TABLE IF NOT EXISTS brain_memory (
    mem_key TEXT PRIMARY KEY,
    mem_value TEXT NOT NULL,
    updated_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS synaptic_log (
    cycle_id INTEGER PRIMARY KEY AUTOINCREMENT,
    utc_time TEXT NOT NULL,
    mesh_seq INTEGER,
    mesh_hash TEXT,
    driver_heals INTEGER,
    status TEXT NOT NULL
);
INSERT OR IGNORE INTO brain_memory (mem_key, mem_value, updated_utc)
VALUES ('trust_mode', 'VERIFIED_LOCAL_ONLY', datetime('now'));
INSERT OR IGNORE INTO brain_memory (mem_key, mem_value, updated_utc)
VALUES ('active_ports', '8102,8182', datetime('now'));
"

# Dual-Port HTTP State Listeners (8102 and 8182)
serve_port() {
    local PORT="$1"
    while true; do
        socat TCP-LISTEN:${PORT},bind=127.0.0.1,reuseaddr,fork SYSTEM:'
            read -r req
            BODY=$(cat "'"$STATE_JSON"'" 2>/dev/null || echo "{\"brain\":\"BOOTING\"}")
            LEN=$(printf "%s" "$BODY" | wc -c)
            printf "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s" "$LEN" "$BODY"
        ' 2>/dev/null
        sleep 1
    done
}

serve_port 8102 &
PID_8102=$!
serve_port 8182 &
PID_8182=$!
trap 'kill $PID_8102 $PID_8182 2>/dev/null; exit 0' INT TERM

# Continuous Memory Consolidation & Synthesis Loop
while true; do
    UTC_NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    MESH_SEQ=$(jq -r '.seq_id // 0' "$MESH_JSON" 2>/dev/null || echo "0")
    MESH_HASH=$(jq -r '.sha256_digest // "NONE"' "$MESH_JSON" 2>/dev/null || echo "NONE")
    SAT_LINK=$(jq -r '.telemetry.satellite_backhaul.link_state // "STANDBY"' "$MESH_JSON" 2>/dev/null || echo "STANDBY")
    GRID_STAT=$(jq -r '.telemetry.power_grid.status // "STANDBY"' "$MESH_JSON" 2>/dev/null || echo "STANDBY")
    EDGE_ID=$(jq -r '.edge_node_id // "IBM-EDGE-UA-SAT-01"' "$EDGE_JSON" 2>/dev/null || echo "IBM-EDGE-UA-SAT-01")
    HEALS=$(jq -r '.auto_heals_executed // 0' "$DRIVER_JSON" 2>/dev/null || echo "0")

    # Persist snapshot to SQLite memory
    sqlite3 "$MEM_DB" "
    INSERT OR REPLACE INTO brain_memory (mem_key, mem_value, updated_utc)
    VALUES ('last_mesh_hash', '$MESH_HASH', '$UTC_NOW');
    INSERT INTO synaptic_log (utc_time, mesh_seq, mesh_hash, driver_heals, status)
    VALUES ('$UTC_NOW', ${MESH_SEQ:-0}, '$MESH_HASH', ${HEALS:-0}, 'ACTIVE');
    "

    TOTAL_MEMORIES=$(sqlite3 "$MEM_DB" "SELECT COUNT(*) FROM synaptic_log;" 2>/dev/null || echo "1")

    # Atomic state output for 8102 & 8182
    jq -n \
        --arg utc "$UTC_NOW" \
        --arg trust "TRUST_ACTIVE_LOCAL_PERSISTENT" \
        --arg hash "$MESH_HASH" \
        --arg sat "$SAT_LINK" \
        --arg grid "$GRID_STAT" \
        --arg edge "$EDGE_ID" \
        --argjson seq "${MESH_SEQ:-0}" \
        --argjson heals "${HEALS:-0}" \
        --argjson cycles "${TOTAL_MEMORIES:-1}" \
        '{
            agent: "SUPER_AGENT_BRAIN_V1",
            trust_state: $trust,
            ports:,
            timestamp_utc: $utc,
            memory_store: {
                engine: "SQLite-Persistent",
                recorded_cycles: $cycles
            },
            fused_telemetry: {
                mesh_seq_id: $seq,
                sha256_anchor: $hash,
                satellite_link: $sat,
                ukraine_grid: $grid,
                ibm_edge_node: $edge,
                driver_auto_heals: $heals
            }
        }' > "${STATE_JSON}.tmp" && mv "${STATE_JSON}.tmp" "$STATE_JSON"

    sleep 10
done
