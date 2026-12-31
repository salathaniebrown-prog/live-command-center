import os, time, json, sqlite3, urllib.request, pathlib

BASE = pathlib.Path.home() / "projects/GIT-BASH"
DB_PATH = BASE / "astra_v343_worlds.db"
LOG_PATH = pathlib.Path(os.environ.get("TMPDIR", "/tmp")) / "astra_v344_selfpilot.log"

def init_db():
    con = sqlite3.connect(str(DB_PATH), timeout=5.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("""
        CREATE TABLE IF NOT EXISTS world_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nx REAL, ny REAL, kind TEXT, ts INTEGER
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS model_autopilot_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER,
            cycle INTEGER,
            world_count INTEGER,
            port_8321_ok INTEGER,
            port_8310_ok INTEGER,
            action TEXT,
            telemetry_json TEXT
        )
    """)
    con.commit()
    return con

def probe_json(url, payload=None, timeout=1.8):
    try:
        if payload is not None:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
        else:
            req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, resp.read().decode("utf-8", "ignore")[:600]
    except Exception as exc:
        return False, str(exc)[:180]

def main():
    con = init_db()
    cycle = 0
    while True:
        cycle += 1
        now_ms = int(time.time() * 1000)
        ok_8321, snap_8321 = probe_json("http://localhost:8321/api/cockpit_bundle")
        ok_8310, snap_8310 = probe_json(
            "http://localhost:8310/rpc",
            {"jsonrpc": "2.0", "id": cycle, "method": "ros2.introspect", "params": {}},
        )

        cur = con.execute("SELECT COUNT(*) FROM world_nodes")
        w_count = cur.fetchone()[0]

        # Autonomous model action based on live telemetry & node density
        if w_count < 12:
            nx = round(0.18 + ((cycle * 0.13) % 0.64), 4)
            ny = round(0.24 + ((cycle * 0.19) % 0.52), 4)
            kind = "AUTO-SOLAR-RELAY" if cycle % 2 == 0 else "AUTO-TWIN-ANCHOR"
            con.execute(
                "INSERT INTO world_nodes (nx, ny, kind, ts) VALUES (?, ?, ?, ?)",
                (nx, ny, kind, now_ms),
            )
            w_count += 1
            action = f"SPAWN_{kind}@{nx},{ny}"
        else:
            action = "ORBITAL_STABILITY_AUDIT_OK"

        summary = json.dumps({"b8321": ok_8321, "r8310": ok_8310, "raw": snap_8321[:180]})
        con.execute(
            """INSERT INTO model_autopilot_log
               (ts, cycle, world_count, port_8321_ok, port_8310_ok, action, telemetry_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (now_ms, cycle, w_count, int(ok_8321), int(ok_8310), action, summary),
        )
        con.commit()

        # Passive WAL checkpoint every 15 cycles so WAL frames stay compact
        if cycle % 15 == 0:
            con.execute("PRAGMA wal_checkpoint(PASSIVE);")

        with open(LOG_PATH, "a") as lf:
            lf.write(f"[{time.strftime('%H:%M:%S')}] CYCLE={cycle} WORLD_NODES={w_count} 8321={ok_8321} 8310={ok_8310} ACTION={action}\n")

        time.sleep(10)

if __name__ == "__main__":
    main()
