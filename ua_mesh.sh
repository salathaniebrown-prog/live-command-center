#!/data/data/com.termux/files/usr/bin/bash
set -u

BASE_DIR="$HOME/live-command-center"
mkdir -p "$BASE_DIR"

PRIV_KEY="$BASE_DIR/mesh_ed25519_priv.pem"
PUB_KEY="$BASE_DIR/mesh_ed25519_pub.pem"
DB_PATH="$BASE_DIR/ua_mesh_ledger.db"
LATEST_JSON="$BASE_DIR/latest_mesh_packet.json"

LAT="50.4501"
LON="30.5234"
POLL_SEC=15

# 1. Generate persistent Ed25519 keypair via OpenSSL
if [ ! -f "$PRIV_KEY" ]; then
    openssl genpkey -algorithm Ed25519 -out "$PRIV_KEY" 2>/dev/null
    chmod 600 "$PRIV_KEY"
fi
if [ ! -f "$PUB_KEY" ]; then
    openssl pkey -in "$PRIV_KEY" -pubout -out "$PUB_KEY" 2>/dev/null
fi
PUB_HEX=$(openssl pkey -in "$PUB_KEY" -pubin -outform DER 2>/dev/null | tail -c 32 | od -An -tx1 | tr -d ' \n')

# 2. Initialize persistent SQLite ledger
sqlite3 "$DB_PATH" "CREATE TABLE IF NOT EXISTS mesh_packets (
    seq_id INTEGER PRIMARY KEY AUTOINCREMENT,
    utc_time TEXT NOT NULL,
    node_pubkey TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    sha256_digest TEXT NOT NULL,
    ed25519_sig TEXT NOT NULL
);"

# 3. Telemetry ingestion + cryptographic signing
collect_and_sign() {
    UTC_NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    SOLAR_RAW=$(curl -sS --connect-timeout 5 --max-time 10 \
        "https://open-meteo.com{LAT}&longitude=${LON}&current=temperature_2m,shortwave_radiation,direct_radiation&hourly=soil_temperature_0cm,soil_moisture_0_to_1cm&forecast_days=1" 2>/dev/null || echo "{}")

    SHORTWAVE=$(echo "$SOLAR_RAW" | jq -r '.current.shortwave_radiation // 0' 2>/dev/null || echo "0")
    DIRECT_RAD=$(echo "$SOLAR_RAW" | jq -r '.current.direct_radiation // 0' 2>/dev/null || echo "0")
    TEMP_C=$(echo "$SOLAR_RAW" | jq -r '.current.temperature_2m // 0' 2>/dev/null || echo "0")
    SOIL_TEMP=$(echo "$SOLAR_RAW" | jq -r '.hourly.soil_temperature_0cm[0] // 0' 2>/dev/null || echo "0")
    SOIL_MOIST=$(echo "$SOLAR_RAW" | jq -r '.hourly.soil_moisture_0_to_1cm[0] // 0' 2>/dev/null || echo "0")

    GRID_RAW=$(curl -sS --connect-timeout 5 --max-time 10 \
        "https://netzfrequenzmessung.de" 2>/dev/null || echo "")

    if [ -n "$GRID_RAW" ]; then
        GRID_STATUS="ONLINE"
        GRID_SAMPLE=$(echo "$GRID_RAW" | tr -d '\r' | awk 'NF{line=$0} END{print line}' | cut -c1-32 | tr -cd '[:alnum:].:-')
        [ -z "$GRID_SAMPLE" ] && GRID_SAMPLE="SYNC_ACTIVE"
    else
        GRID_STATUS="ISLAND_FALLBACK"
        GRID_SAMPLE="LOCAL_HOLD"
    fi

    PAYLOAD=$(jq -c -n \
        --arg region "UA-CENTRAL-MESH" \
        --arg utc "$UTC_NOW" \
        --arg grid_status "$GRID_STATUS" \
        --arg grid_sample "$GRID_SAMPLE" \
        --argjson sw "${SHORTWAVE:-0}" \
        --argjson dr "${DIRECT_RAD:-0}" \
        --argjson tc "${TEMP_C:-0}" \
        --argjson st "${SOIL_TEMP:-0}" \
        --argjson sm "${SOIL_MOIST:-0}" \
        '{
            region: $region,
            utc: $utc,
            solar_soil: {
                shortwave_wm2: $sw,
                direct_wm2: $dr,
                ambient_c: $tc,
                soil_temp_0cm_c: $st,
                soil_moisture_m3m3: $sm
            },
            power_grid: {
                zone: "ENTSO-E_CE_UA",
                status: $grid_status,
                sample: $grid_sample
            }
        }')

    TMP_PAY=$(mktemp)
    printf '%s' "$PAYLOAD" > "$TMP_PAY"

    SHA256_HEX=$(openssl dgst -sha256 "$TMP_PAY" | awk '{print $NF}')
    SIG_HEX=$(openssl pkeyutl -sign -inkey "$PRIV_KEY" -rawin -in "$TMP_PAY" 2>/dev/null | od -An -tx1 | tr -d ' \n')
    rm -f "$TMP_PAY"

    SAFE_PAYLOAD=$(printf '%s' "$PAYLOAD" | sed "s/'/''/g")
    SEQ_ID=$(sqlite3 "$DB_PATH" "INSERT INTO mesh_packets (utc_time, node_pubkey, payload_json, sha256_digest, ed25519_sig)
        VALUES ('$UTC_NOW', '$PUB_HEX', '$SAFE_PAYLOAD', '$SHA256_HEX', '$SIG_HEX');
        SELECT last_insert_rowid();")

    jq -n \
        --argjson seq "${SEQ_ID:-0}" \
        --arg utc "$UTC_NOW" \
        --arg pub "$PUB_HEX" \
        --arg hash "$SHA256_HEX" \
        --arg sig "$SIG_HEX" \
        --argjson data "$PAYLOAD" \
        '{
            seq_id: $seq,
            timestamp_utc: $utc,
            node_pubkey: $pub,
            sha256_digest: $hash,
            ed25519_sig: $sig,
            telemetry: $data
        }' > "${LATEST_JSON}.tmp" && mv "${LATEST_JSON}.tmp" "$LATEST_JSON"

    echo "[OK] SEQ=${SEQ_ID} HASH=${SHA256_HEX:0:16} GRID=${GRID_STATUS}"
}

# 4. Local HTTP JSON server on 127.0.0.1:8091
serve_http() {
    while true; do
        socat TCP-LISTEN:8091,bind=127.0.0.1,reuseaddr,fork SYSTEM:'
            read -r req
            BODY=$(cat "'"$LATEST_JSON"'" 2>/dev/null || echo "{\"status\":\"INITIALIZING\"}")
            LEN=$(printf "%s" "$BODY" | wc -c)
            printf "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s" "$LEN" "$BODY"
        ' 2>/dev/null
        sleep 1
    done
}

serve_http &
HTTP_PID=$!
trap 'kill $HTTP_PID 2>/dev/null; exit 0' INT TERM

while true; do
    collect_and_sign
    sleep "$POLL_SEC"
done
