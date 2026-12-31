#!/data/data/com.termux/files/usr/bin/python3
import json, math, shutil, subprocess, sys, time, urllib.request

def fetch_json(url):
    try:
        with urllib.request.urlopen(url, timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}

def get_pulse():
    return fetch_json("http://localhost:8355/api/assistant/pulse")

def compute_harmonic_vector(pulse):
    h = pulse.get("htop_5d", {})
    coh = float(h.get("coherence", 99.0))
    sats = pulse.get("planetary", {}).get("satellites", [])
    iss_alt = float(sats[0]["alt_km"]) if sats else 418.4
    base_hz = round(110.0 + (coh - 95.0) * 24.0 + (iss_alt % 17.0) * 3.1, 2)
    phase_lock = round(math.sin(time.time() / 5.0) * 0.5 + 0.5, 4)
    return {"carrier_hz": base_hz, "saturn_sub_hz": round(base_hz / 9.583, 2), "pluto_sub_hz": round(base_hz / 39.482, 2), "phase_lock": phase_lock}

def format_summary():
    d = get_pulse()
    rh = fetch_json("http://localhost:8355/api/ram/heal")
    pq = fetch_json("http://localhost:8355/api/pqc/context")
    fw = fetch_json("http://localhost:8355/api/fw1/osiris")
    si = fetch_json("http://localhost:8355/api/silicon/fabric")

    eps = rh.get("endpoints", {})
    solid = sum(1 for v in eps.values() if v == "ROCK_SOLID")
    total_ep = len(eps) or 8
    free_mb = rh.get("ram", {}).get("free_mb", "N/A")

    p11 = list((fw.get("ports_11") or {}).values())
    up11 = [x for x in p11 if x.get("up")]
    avg_rtt = round(sum(float(x.get("rtt_ms", 0)) for x in up11) / max(1, len(up11)), 2)
    fw1 = fw.get("fw1", {})

    merkle = (pq.get("merkle_root") or "N/A")[:14]
    loss = pq.get("adam_loss", "N/A")

    units = si.get("units", [])
    avg_sil_util = round(sum(float(u.get("util_pct", 0)) for u in units) / max(1, len(units)), 1)
    tot_w = si.get("total_watts", "N/A")

    h = d.get("htop_5d", {})
    coh = float(h.get("coherence", 99.1))
    tsl_turb = round(1.1 + (coh - 95.0) * 0.14, 2)
    sats = ", ".join(f"{s['name']}({s['alt_km']}km)" for s in d.get("planetary", {}).get("satellites", []))

    return "\n".join([
        f"[ASTRA v503 MASTER PULSE // GREENSBORO-NODE-01]",
        f"  SPINE & RAM : {solid}/{total_ep} ROCK_SOLID | FREE_RAM: {free_mb}MB | 11P_UP: {len(up11)}/11 (AVG_RTT: {avg_rtt}ms)",
        f"  PQC & ADAM  : ML-KEM-1024/ML-DSA-87 | MERKLE: {merkle}... | ADAM_LOSS: {loss}",
        f"  SILICON (8) : NPU/TPU/LPU/ASIC/PHOTONIC/FPGA/QPU/TSU | AVG_UTIL: {avg_sil_util}% | {tot_w}W",
        f"  FW1 & NEBULA: {fw1.get('speed_kmh', 0)}km/h G{fw1.get('gear', 7)} {fw1.get('rpm', 0)}RPM | 5D: {h.get('active')} ({coh}%) | TSL_TURB: {tsl_turb}",
        f"  ORBITAL     : Saturn(9.58AU), Pluto(39.48AU) | {sats}"
    ])

def speak_summary(text):
    tts = shutil.which("termux-tts-speak")
    if tts:
        clean = text.replace("\n", " ").replace("[", "").replace("]", "")
        subprocess.Popen([tts, "-r", "1.12", clean], start_new_session=True)
        return True
    return False

if __name__ == "__main__":
    msg = format_summary()
    print(msg)
    if "--speak" in sys.argv:
        ok = speak_summary(msg)
        print("[TTS-OK] Spoken via termux-tts-speak" if ok else "[TTS-INFO] termux-tts-speak binary not found")
