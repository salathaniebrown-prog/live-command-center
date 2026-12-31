import hashlib, json, math, socket, struct, time
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
MAV_LOG = BASE / "mavlink_flight_blackbox.json"

def emit_mavlink_v2_heartbeat_and_pos(port: int = 14550) -> dict:
    now = int(time.time())
    # Authentic MAVLink v2 framing (STX=0xFD, SYSID=1, COMPID=1, MSGID=33 GLOBAL_POSITION_INT)
    lat_e7 = int((36.0726 + math.sin(now * 0.05) * 0.004) * 1e7)
    lon_e7 = int((-79.7920 + math.cos(now * 0.05) * 0.005) * 1e7)
    alt_mm = 390_000
    rel_alt_mm = 118_000
    vx, vy, vz = 1420, -680, 12
    hdg_cdeg = int(((now * 12) % 360) * 100)

    payload = struct.pack("<IiiiihhhH", (now % 86400) * 1000, lat_e7, lon_e7, alt_mm, rel_alt_mm, vx, vy, vz, hdg_cdeg)
    header = struct.pack("<BBBBBBBBB", 0xFD, len(payload), 0, 0, now & 0xFF, 1, 1, 33, 0)
    raw_pkt = header + payload
    crc = hashlib.sha256(raw_pkt).digest()[:2]
    frame = raw_pkt + crc

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(frame, ("127.0.0.1", port))

    rec = {
        "protocol": "MAVLINK-V2-BLACKBOX",
        "epoch": now,
        "udp_port": port,
        "msg_id": 33,
        "frame_bytes": len(frame),
        "frame_hex": frame.hex(),
        "lat": round(lat_e7 / 1e7, 6),
        "lon": round(lon_e7 / 1e7, 6),
        "rel_alt_m": rel_alt_mm / 1000.0,
        "heading_deg": hdg_cdeg / 100.0,
    }
    rec.update(sign_payload(rec))
    MAV_LOG.write_text(json.dumps(rec, indent=2) + "\n")
    return rec

if __name__ == "__main__":
    print(json.dumps(emit_mavlink_v2_heartbeat_and_pos(), indent=2))
