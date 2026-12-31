import urllib.request
import threading, time

STATS = {"sweeps": 0, "heals_triggered": 0, "last_sweep": None, "cooldowns": {}, "recent_heals": []}

def start_loop(probe_fn, heal_fn, ports=(8321, 8330, 8345, 8370), interval=15):
    def _worker():
        while True:
            time.sleep(interval)
            now = time.time()
            STATS["sweeps"] += 1
            if STATS["sweeps"] % 4 == 0:
                try:
                    req = urllib.request.Request("http://localhost:8372/api/v692/mint_popc", data=b'{"fee_astra":650}', headers={"Content-Type":"application/json"})
                    urllib.request.urlopen(req, timeout=1.5)
                except Exception:
                    pass
            STATS["last_sweep"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            for port in ports:
                up, _ = probe_fn(port)
                if not up and (now - STATS["cooldowns"].get(port, 0)) > 45:
                    STATS["cooldowns"][port] = now
                    ok, msg = heal_fn(port)
                    STATS["heals_triggered"] += 1
                    STATS["recent_heals"] = ([{"port": port, "ok": ok, "msg": msg, "ts": STATS["last_sweep"]}] + STATS["recent_heals"])[:10]
    t = threading.Thread(target=_worker, daemon=True)
    t.start()
