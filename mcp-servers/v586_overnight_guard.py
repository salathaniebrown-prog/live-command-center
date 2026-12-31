import os, time, json, socket, sqlite3, datetime, subprocess
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
BACKUPS = ROOT / "backups"
BACKUPS.mkdir(parents=True, exist_ok=True)
LOG_FILE = BACKUPS / "night_shift_telemetry.jsonl"
DB_PATH = ROOT / "astra_kernel_wal.db"
LAST_6AM_FILE = BACKUPS / ".last_6am_date"

SERVICES = (
    (8321, "mesh_3d_8321_host.py", "[m]esh_3d_8321_host.py", "mesh_3d_8321.log"),
    (8335, "v583_kernel_runtime.py", "[v]583_kernel_runtime.py", "v583_kernel.log"),
    (8330, "vault_8330_live.py", "[v]ault_8330_live.py", "vault_8330.log"),
)

def port_up(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.3)
    ok = (s.connect_ex(("localhost", port)) == 0)
    s.close()
    return ok

def free_ram_mb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return 512.0

def start_service(script_name, log_name):
    tmp = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"
    log_path = Path(tmp) / log_name
    script_path = ROOT / "mcp-servers" / script_name
    if script_path.exists():
        f = open(log_path, "a")
        subprocess.Popen(["nice", "-n", "10", "python3", "-u", str(script_path)], stdout=f, stderr=f)

def run_6am_backup(now_dt):
    today_str = now_dt.strftime("%Y-%m-%d")
    if LAST_6AM_FILE.exists() and LAST_6AM_FILE.read_text().strip() == today_str:
        return
    if DB_PATH.exists():
        dest = BACKUPS / f"astra_kernel_wal_6am_{now_dt.strftime('%Y%m%d_%H%M')}.db"
        src = sqlite3.connect(str(DB_PATH))
        dst = sqlite3.connect(str(dest))
        src.backup(dst)
        dst.close()
        src.close()
        snaps = sorted(BACKUPS.glob("astra_kernel_wal_6am_*.db"))
        for old in snaps[:-7]:
            old.unlink(missing_ok=True)
    subprocess.run(["rm", "-f", str(ROOT / ".git" / "index.lock")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["git", "add", "-A"], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["git", "commit", "-m", f"v586: overnight 6am build seal {today_str}"], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    LAST_6AM_FILE.write_text(today_str)

def main():
    last_log_min = -1
    while True:
        now = datetime.datetime.now()
        ram = free_ram_mb()
        healed = []

        for port, script, _, log_name in SERVICES:
            if not port_up(port):
                start_service(script, log_name)
                healed.append(port)

        if now.hour == 6 and now.minute < 5:
            run_6am_backup(now)

        if now.minute != last_log_min and (now.minute % 15 == 0 or healed):
            last_log_min = now.minute
            entry = {
                "ts": now.strftime("%Y-%m-%d %H:%M:%S"),
                "free_ram_mb": ram,
                "healed_ports": healed,
                "status": "GUARDED"
            }
            with open(LOG_FILE, "a") as lf:
                lf.write(json.dumps(entry) + "\n")

        time.sleep(10)

if __name__ == "__main__":
    main()
