import os, time, socket, sqlite3, subprocess

BASE = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")
TMP_DIR = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"

SERVICES = (
    (8355, "chronicles_v13_8355.py", "astra_chronicles_8355.log"),
    (8350, "astra_master_8350.py", "astra_master_8350.log"),
    (8340, "nexus_nb07_8340.py", "astra_nexus_8340.log"),
    (8335, "astra_lab_8335.py", "astra_lab_8335.log"),
    (8330, "ue6_datacenter_8330.py", "astra_ue6_8330.log"),
    (8325, "hypermesh_8325.py", "astra_hypermesh_8325.log"),
    (8321, "mesh_3d.py", "astra_mesh_8321.log"),
    (8360, "v381_apex_spine_8360.py", "astra_apex_8360.log"),
)

def port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.8)
        return s.connect_ex(("localhost", port)) == 0

def log_bus(msg):
    try:
        con = sqlite3.connect(DB_PATH, timeout=5)
        cols = [r[1] for r in con.execute("PRAGMA table_info(v427_mission_bus)")]
        vals = []
        for c in cols:
            if c == "id":
                continue
            elif c in ("ts", "timestamp", "created_at"):
                vals.append(time.strftime("%Y-%m-%d %H:%M:%S"))
            elif c in ("source", "sender", "origin", "node", "actor"):
                vals.append("v431_AUTOHEAL")
            else:
                vals.append(msg)
        insert_cols = [c for c in cols if c != "id"]
        q = f"INSERT INTO v427_mission_bus ({','.join(insert_cols)}) VALUES ({','.join('?' for _ in insert_cols)})"
        con.execute(q, vals)
        con.commit()
        con.close()
    except Exception:
        pass

def heal_loop():
    while True:
        for port, script, logname in SERVICES:
            script_path = os.path.join(BASE, script)
            if not os.path.exists(script_path):
                continue
            if not port_open(port):
                bracket = "[" + script[0] + "]" + script[1:]
                log_path = os.path.join(TMP_DIR, logname)
                cmd = f'(PID=$(pgrep -f "{bracket}" || true); [ -n "$PID" ] && kill -TERM $PID 2>/dev/null; sleep 1; nohup python3 -u "{script_path}" >> "{log_path}" 2>&1 &)'
                subprocess.Popen(["bash", "-c", cmd], start_new_session=True)
                log_bus(f"AUTO-HEAL respawned :{port} ({script})")
        time.sleep(15)

if __name__ == "__main__":
    heal_loop()
