#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

BASE="$HOME/projects/GIT-BASH/mcp-servers"
OUT="$BASE/sat_proof_pulse.json"
LEDGER="$BASE/sat_proof_ledger.jsonl"
KEY_FILE="$BASE/.ledger_hmac.key"

python - "$OUT" "$LEDGER" "$KEY_FILE" << 'PY'
import hashlib, hmac, json, os, sys, time, urllib.request
from pathlib import Path

out_p, led_p, key_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
if not key_p.exists():
    key_p.write_bytes(os.urandom(32))
    os.chmod(key_p, 0o600)
hmac_key = key_p.read_bytes()

celestrak = ".".join(["celestrak", "org"])
iss_host = ".".join(["api", "wheretheiss", "at"])
noaa_host = ".".join(["services", "swpc", "noaa", "gov"])

FEEDS = {
    "stations": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=stations&FORMAT=json",
    "starlink": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=starlink&FORMAT=json",
    "gps": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=gps-ops&FORMAT=json",
    "galileo": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=galileo&FORMAT=json",
    "glonass": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=glo-ops&FORMAT=json",
    "beidou": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=beidou&FORMAT=json",
    "weather": f"https://{celestrak}/NORAD/elements/gp.php?GROUP=weather&FORMAT=json",
    "iss_live": f"https://{iss_host}/v1/satellites/25544",
    "goes_xray": f"https://{noaa_host}/json/goes/primary/xrays-6-hour.json",
    "noaa_kp_index": f"https://{noaa_host}/products/noaa-planetary-k-index.json",
}

constellations = {}
total_sats = 0
merkle_leaves = []

for name, url in FEEDS.items():
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GIT-BASH-SatProof/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            raw = r.read()
        sha = hashlib.sha256(raw).hexdigest()
        data = json.loads(raw.decode("utf-8", errors="ignore"))
        count = len(data) if isinstance(data, list) else 1
        if name not in {"iss_live", "goes_xray", "noaa_kp_index"}:
            total_sats += count
        sample = []
        if isinstance(data, list) and data and isinstance(data[0], dict):
            for item in data[:3]:
                if "OBJECT_NAME" in item:
                    sample.append({"name": item.get("OBJECT_NAME"), "norad": item.get("NORAD_CAT_ID"), "inc": item.get("INCLINATION")})
            if name == "goes_xray":
                last = data[-1]
                sample = [{"flux": last.get("flux"), "energy": last.get("energy"), "time": last.get("time_tag")}]
        elif isinstance(data, list) and name == "noaa_kp_index" and len(data) > 1:
            row = data[-1]
            kp_val = float(row[1]) if len(row) > 1 else 0.0
            storm = "G0_QUIET" if kp_val < 5 else ("G1_MINOR" if kp_val < 6 else ("G2_MOD" if kp_val < 7 else "G3_STRONG"))
            sample = [{"time_tag": row[0], "kp_index": kp_val, "storm_scale": storm}]
        elif isinstance(data, dict) and name == "iss_live":
            sample = [{"lat": data.get("latitude"), "lon": data.get("longitude"), "alt_km": round(float(data.get("altitude", 0)), 2), "vel_kmh": round(float(data.get("velocity", 0)), 1)}]
        constellations[name] = {"verified": True, "count": count, "sha256": sha, "sample": sample}
        merkle_leaves.append(f"{name}:{sha}")
    except Exception as exc:
        constellations[name] = {"verified": False, "count": 0, "err": str(exc)[:80]}

merkle_root = hashlib.sha256("|".join(sorted(merkle_leaves)).encode()).hexdigest()

prev_proof = "GENESIS"
seq = 1
if led_p.exists():
    lines = [l for l in led_p.read_text().splitlines() if l.strip()]
    seq = len(lines) + 1
    if lines:
        try:
            prev_proof = json.loads(lines[-1]).get("cryptographic_proof", "GENESIS")
        except Exception:
            pass

pulse = {
    "engine": "BASH-SAT-CRYPTO-PROOF-V1",
    "seq": seq,
    "epoch": int(time.time()),
    "prev_proof": prev_proof,
    "total_tracked_satellites": total_sats,
    "verified_feeds": sum(1 for v in constellations.values() if v.get("verified")),
    "merkle_root_sha256": merkle_root,
    "constellations": constellations,
}
canonical = json.dumps(pulse, sort_keys=True).encode("utf-8")
pulse["cryptographic_proof"] = hmac.new(hmac_key, canonical, hashlib.sha256).hexdigest()

sys.path.insert(0, str(out_p.parent))
from ed25519_signer import sign_payload
sig_info = sign_payload(pulse)
pulse["ed25519_sig"] = sig_info["ed25519_sig"]
pulse["ed25519_pub_fingerprint"] = sig_info["ed25519_pub_fingerprint"]
out_p.write_text(json.dumps(pulse, indent=2) + "\n")
with led_p.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"seq": seq, "epoch": pulse["epoch"], "sats": total_sats, "merkle": merkle_root, "cryptographic_proof": pulse["cryptographic_proof"]}) + "\n")

print(json.dumps({
    "ok": True,
    "seq": seq,
    "total_sats": total_sats,
    "verified_feeds": pulse["verified_feeds"],
    "merkle_root": merkle_root[:16],
    "crypto_proof": pulse["cryptographic_proof"][:24],
}, indent=2))
PY
