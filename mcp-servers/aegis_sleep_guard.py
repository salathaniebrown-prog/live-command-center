import os, socket, subprocess, time, urllib.request

BASE = os.path.expanduser("~/projects/GIT-BASH")
LOG_DIR = os.path.join(BASE, "logs")
GUARD_LOG = os.path.join(LOG_DIR, "aegis_sleep_guard.log")
os.makedirs(LOG_DIR, exist_ok=True)

PORTS = (8321, 8310, 8322, 8088, 8090)

def log_evt(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(GUARD_LOG, "a") as f:
        f.write(f"[{ts}] [AEGIS-PRIME] {msg}\n")

def port_open(port):
    try:
        s = socket.create_connection(("localhost", port), timeout=0.6)
        s.close()
        return True
    except Exception:
        return False

def trim_logs():
    for fn in os.listdir(LOG_DIR):
        fp = os.path.join(LOG_DIR, fn)
        if os.path.isfile(fp) and os.path.getsize(fp) > 2 * 1024 * 1024:
            with open(fp, "rb") as f:
                f.seek(-512 * 1024, os.SEEK_END)
                tail = f.read()
            with open(fp, "wb") as f:
                f.write(tail)

def guard_loop():
    subprocess.run(["termux-wake-lock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log_evt("OVERNIGHT SLEEP-GUARD ARMED // WAKE-LOCK ACTIVE")
    last_heal = 0.0
    last_report = 0.0

    while True:
        try:
            if not port_open(8321):
                log_evt("PORT 8321 DOWN -> AUTO-RESTARTING mesh_3d.py")
                env = os.environ.copy()
                env["PYTHONPATH"] = os.path.join(BASE, "mcp-servers")
                with open(os.path.join(LOG_DIR, "mesh_3d.log"), "a") as out:
                    subprocess.Popen(
                        ["python3", "-u", os.path.join(BASE, "mcp-servers", "mesh_3d.py")],
                        cwd=BASE, env=env, stdout=out, stderr=out, start_new_session=True
                    )
                time.sleep(3)

            load1, _, _ = os.getloadavg()
            now = time.time()
            if load1 > 11.5 and (now - last_heal > 90):
                last_heal = now
                try:
                    req = urllib.request.Request("http://localhost:8321/api/heal", method="POST")
                    urllib.request.urlopen(req, timeout=2.0).read()
                    log_evt(f"AUTO-HEAL TRIGGERED (load1={load1:.2f})")
                except Exception:
                    pass

            down = [str(p) for p in PORTS if not port_open(p)]
            if down:
                log_evt("WATCHDOG STANDBY PORTS: " + ",".join(down))

            if now - last_report > 3600:
                last_report = now
                try:
                    urllib.request.urlopen("http://localhost:8321/api/export_report", timeout=4.0).read()
                    log_evt("HOURLY AUDIT REPORT ARCHIVED")
                except Exception:
                    pass
            trim_logs()
        except Exception as exc:
            log_evt("GUARD RECOVERED: " + str(exc))

        time.sleep(20)

if __name__ == "__main__":
    guard_loop()
