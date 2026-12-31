#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

BASE="$HOME/projects/GIT-BASH/mcp-servers"
OUT="$BASE/hyper_solar_pulse.json"
HOST="https://open-meteo.com"
PATH_Q="/v1/forecast?latitude=36.0726&longitude=-79.7920&current=shortwave_radiation,direct_radiation,diffuse_radiation,cloud_cover,temperature_2m,wind_speed_10m&timezone=America%2FNew_York"

RAW=$(curl -fsSL --max-time 6 "https://${HOST}${PATH_Q}")
SHA=$(printf '%s' "$RAW" | sha256sum | awk '{print $1}')

python - "$RAW" "$SHA" "$OUT" << 'PY'
import json, sys, time
from pathlib import Path

raw, sha, out_p = json.loads(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
cur = raw.get("current", {})
ghi = float(cur.get("shortwave_radiation", 0.0))
dni = float(cur.get("direct_radiation", 0.0))
dhi = float(cur.get("diffuse_radiation", 0.0))
temp = float(cur.get("temperature_2m", 0.0))
cloud = float(cur.get("cloud_cover", 0.0))

cell_temp = temp + (ghi / 800.0) * 25.0
temp_factor = max(0.75, 1.0 - 0.004 * (cell_temp - 25.0))
est_kw_yield = round((ghi / 1000.0) * temp_factor, 4)
clearness_idx = round(dni / max(1.0, ghi), 3) if ghi > 0 else 0.0

pulse = {
    "engine": "BASH-HYPER-SOLAR-V1",
    "epoch": int(time.time()),
    "obs_time": cur.get("time", ""),
    "coords": [36.0726, -79.7920],
    "ghi_wm2": round(ghi, 1),
    "dni_wm2": round(dni, 1),
    "dhi_wm2": round(dhi, 1),
    "cloud_pct": cloud,
    "ambient_c": temp,
    "cell_temp_c": round(cell_temp, 2),
    "pv_yield_kw_per_kwp": est_kw_yield,
    "beam_ratio": clearness_idx,
    "payload_sha256": sha,
}
out_p.write_text(json.dumps(pulse, indent=2) + "\n")
print(json.dumps({"ok": True, "ghi_wm2": pulse["ghi_wm2"], "pv_kw": est_kw_yield, "sha16": sha[:16]}))
PY
