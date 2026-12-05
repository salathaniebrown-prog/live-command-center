import os, gc, json, time, sqlite3, subprocess, urllib.request
from mesh_hmac_verify import verify_packet

BASE_DIR = os.path.expanduser("~/live-command-center")
STATE_FILE = os.path.join(BASE_DIR, "state", "mesh_30d_ledger.json")
PROTECTED = ("mesh-30d-bus", "dashboard-server", "trinity-core", "telemetry-sentinel", "astra-hud")

def get_ram_pct():
    m = {l.split()[0].rstrip(":"): int(l.split()[1]) for l in open("/proc/meminfo")}
    return round(((m["MemTotal"] - m["MemAvailable"]) / m["MemTotal"]) * 100.0, 1)

def truncate_all_wal():
    count = 0
    for root, _, files in os.walk(BASE_DIR):
        for fn in files:
            if fn.endswith((".db", ".sqlite")):
                try:
                    c = sqlite3.connect(os.path.join(root, fn), timeout=1)
                    c.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                    c.close()
                    count += 1
                except Exception:
                    pass
    return count

def run_governance_sync():
    ram_before = get_ram_pct()
    wal_count = truncate_all_wal()
    subprocess.run(["pm2", "flush"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gc.collect()

    ram_after = get_ram_pct()
    if ram_after >= 70.0:
        out = subprocess.check_output(["pm2", "jlist"], text=True)
        for proc in json.loads(out):
            name = proc.get("name", "")
            if name and not any(p in name for p in PROTECTED):
                subprocess.run(["pm2", "restart", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ram_after = get_ram_pct()

    hmac_ok, cycle, mhash = False, 0, "NONE"
    if os.path.exists(STATE_FILE):
        raw = open(STATE_FILE).read()
        hmac_ok, data = verify_packet(raw)
        cycle = data.get("cycle", 0)
        mhash = data.get("mesh_hash", "")[:16]

    print(f"[GOV-SYNC] RAM: {ram_before}% -> {ram_after}% | WALs Truncated: {wal_count}")
    print(f"[TELEMETRY] HMAC Verified: {hmac_ok} | Cycle: #{cycle} | Hash: {mhash}")

if __name__ == "__main__":
    run_governance_sync()
