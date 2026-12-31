#!/data/data/com.termux/files/usr/bin/python3
import math, socket, time

PORTS_11 = [8355, 8350, 8340, 8335, 8330, 8325, 8321, 8310, 8099, 8090, 8080]

def scan_11_ports():
    out = {}
    for pt in PORTS_11:
        t0 = time.perf_counter()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.15)
            up = (s.connect_ex(("127.0.0.1", pt)) == 0)
        rtt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        out[str(pt)] = {"up": up, "rtt_ms": rtt_ms}
    return out

def get_fw1_osiris_frame():
    t = time.time()
    # FW1 Power Unit & Aero Telemetry (60Hz interpolatable state)
    speed_kmh = round(318.0 + 34.0 * math.sin(t * 0.65), 1)
    gear = min(8, max(3, int((speed_kmh - 140.0) // 26.0)))
    rpm = int(10800 + (speed_kmh % 28.0) * 145)
    ers_mj = round(2.8 + 1.1 * math.cos(t * 0.4), 2)

    # Global IP Telemetry, Flight Corridors, Rocket Ascents & Ionosphere Activity
    flights = [
        {"id": "GSO-ATL-402", "lat": round(36.07 - 2.3 * abs(math.sin(t * 0.05)), 3), "lon": round(-79.79 - 4.6 * abs(math.sin(t * 0.05)), 3), "fl": 370, "mach": 0.84},
        {"id": "OSIRIS-RECON-09", "lat": round(48.2 * math.sin(t * 0.04), 3), "lon": round(((t * 3.5) % 360.0) - 180.0, 3), "fl": 620, "mach": 2.45},
        {"id": "PAC-TRANSPONDER-17", "lat": round(21.3 + 14.0 * math.cos(t * 0.03), 3), "lon": round(-157.8 + 25.0 * math.sin(t * 0.03), 3), "fl": 410, "mach": 0.88}
    ]
    rockets = [
        {"vehicle": "STARSHIP-IFT-ORBIT", "stage": "S2-RAPTOR-VAC", "alt_km": round(184.0 + (t % 90.0) * 1.4, 1), "vel_kms": 7.68, "az_deg": 97.4},
        {"vehicle": "FALCON-HEAVY-GSO", "stage": "MECO-BOOSTER-RTLS", "alt_km": round(68.2 + (t % 60.0) * 0.9, 1), "vel_kms": 2.34, "az_deg": 44.1}
    ]
    atmosphere = {
        "kp_index": round(2.4 + 0.8 * abs(math.sin(t * 0.1)), 2),
        "solar_flux_sfu": 168.4,
        "thermosphere_k": round(940.0 + 35.0 * math.cos(t * 0.15), 1),
        "tec_units": 34.2
    }
    ip_flows = [
        {"src": "192.168.1.68", "dst": "10.0.1.10-39", "proto": "PQC-QUIC/8321", "pps": int(48200 + 4100 * math.sin(t))},
        {"src": "192.168.1.68", "dst": "127.0.0.1:8355", "proto": "PROM-WAL/8355", "pps": int(19400 + 1800 * math.cos(t))}
    ]

    return {
        "ts": t,
        "engine": "FW1-OSIRIS-STATELESS-WEBGPU-60HZ",
        "ports_11": scan_11_ports(),
        "fw1": {"speed_kmh": speed_kmh, "gear": gear, "rpm": rpm, "ers_mj": ers_mj, "drs": speed_kmh > 332.0},
        "osiris": {"flights": flights, "rockets": rockets, "atmosphere": atmosphere, "ip_flows": ip_flows}
    }
