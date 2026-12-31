import hashlib, json, math, subprocess, time
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
RF_STATE = BASE / "rf_proximity_radar.json"
GS_LAT = 36.0726
GS_LON = -79.7920

def _hash_id(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10].upper()

def scan_rf_proximity() -> dict:
    blips = []

    # 1. Live Wi-Fi RF Scan via Termux:API (privacy-hashed BSSID + live RSSI)
    try:
        res = subprocess.run(["termux-wifi-scaninfo"], capture_output=True, text=True, timeout=6)
        if res.returncode == 0 and res.stdout.strip().startswith("["):
            aps = json.loads(res.stdout)
            for idx, ap in enumerate(aps[:16]):
                rssi = int(ap.get("rssi", -75))
                bssid = str(ap.get("bssid", f"ap-{idx}"))
                ssid = str(ap.get("ssid", "")).strip() or "HIDDEN_AP"
                freq = int(ap.get("frequency_mhz", 2412))
                ang = (int(_hash_id(bssid)[:4], 16) / 65535.0) * 2.0 * math.pi
                dist_deg = max(0.0008, min(0.008, (abs(rssi) - 30) * 0.00011))
                blips.append({
                    "id": f"WIFI-{_hash_id(bssid)[:6]}",
                    "band": "5GHz" if freq >= 5000 else "2.4GHz",
                    "label": ssid[:14],
                    "rssi_dbm": rssi,
                    "lat": round(GS_LAT + math.sin(ang) * dist_deg, 6),
                    "lon": round(GS_LON + math.cos(ang) * dist_deg / math.cos(math.radians(GS_LAT)), 6),
                })
    except Exception:
        pass

    # 2. Live Local LAN/ARP Neighbors from Kernel ARP Table
    arp_p = Path("/proc/net/arp")
    try:
        has_arp = arp_p.exists()
    except PermissionError:
        has_arp = False
    if has_arp:
        for line in arp_p.read_text(errors="ignore").splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 4 and parts[3] != "00:00:00:00:00:00":
                ip, mac = parts[0], parts[3]
                ang = (int(_hash_id(mac)[:4], 16) / 65535.0) * 2.0 * math.pi
                blips.append({
                    "id": f"LAN-{_hash_id(mac)[:6]}",
                    "band": "ARP-LAN",
                    "label": ip,
                    "rssi_dbm": -42,
                    "lat": round(GS_LAT + math.sin(ang) * 0.0014, 6),
                    "lon": round(GS_LON + math.cos(ang) * 0.0014 / math.cos(math.radians(GS_LAT)), 6),
                })

    radar = {
        "schema": "GIT-BASH-RF-PROXIMITY-RADAR-V1",
        "epoch": int(time.time()),
        "hub": "Greensboro-NC (36.0726N,-79.7920W)",
        "blip_count": len(blips),
        "blips": blips,
    }
    radar.update(sign_payload(radar))
    RF_STATE.write_text(json.dumps(radar, indent=2) + "\n")
    return radar

if __name__ == "__main__":
    print(json.dumps(scan_rf_proximity(), indent=2))
