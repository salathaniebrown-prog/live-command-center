import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
sup_path = os.path.join(base, "v439_dc_db_ai_supervisor.py")

txt = open(sup_path, "r", encoding="utf-8").read()

# 1. Add per-port 60s cooldown so a slow-starting server never gets killed mid-boot
old_fn = "def restart_service(port):"
new_fn = """LAST_BOOT = {}

def restart_service(port, force=False):
    now = time.time()
    if not force and (now - LAST_BOOT.get(port, 0)) < 60:
        return False, f"Cooldown active for :{port}"
    LAST_BOOT[port] = now"""

if "LAST_BOOT = {}" not in txt:
    txt = txt.replace(old_fn, new_fn, 1)
    txt = txt.replace("ok, msg = restart_service(p)", "ok, msg = restart_service(p, force=True)")
    txt = txt.replace("time.sleep(12)", "time.sleep(45)")
    open(sup_path, "w", encoding="utf-8").write(txt)
    print("PATCHED v439 supervisor with 60s anti-thrash cooldown + 45s poll")

guard = os.path.expanduser("~/astra_elite_overnight_guard.sh")
if os.path.exists(guard):
    gtxt = open(guard, "r", encoding="utf-8").read()
    lines = [ln for ln in gtxt.splitlines() if "v431_autoheal_spine.py" not in ln]
    open(guard, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("CLEANED duplicate v431 hook from overnight guard")
