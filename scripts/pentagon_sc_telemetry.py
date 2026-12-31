import os, json, time, socket, subprocess, glob

SERVICES = (
    ("WING-1: INFRA-SRE", 8125, "8125"),
    ("WING-2: MESH-3D", 8321, "mesh_3d"),
    ("WING-3: SHELL-CATCHER", 8329, "8329"),
    ("WING-4: FORENSIC-AST", 8090, "8090"),
    ("WING-5: LLAMA-GGUF", 8085, "llama-server"),
)

def probe_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", int(port))) == 0

def get_real_cpu_mhz():
    freqs = []
    for p in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")):
        try:
            with open(p) as f:
                freqs.append(int(f.read().strip()) // 1000)
        except Exception:
            pass
    return freqs

def get_real_host_stats():
    load1, load5, _ = os.getloadavg() if hasattr(os, "getloadavg") else (0.0, 0.0, 0.0)
    mem_used_mb, mem_total_mb = 0, 0
    try:
        with open("/proc/meminfo") as f:
            info = dict(line.split(":", 1) for line in f if ":" in line)
        mem_total_mb = int(info["MemTotal"].split()[0]) // 1024
        mem_avail_mb = int(info["MemAvailable"].split()[0]) // 1024
        mem_used_mb = mem_total_mb - mem_avail_mb
    except Exception:
        pass
    return {
        "load_1m": round(load1, 2),
        "load_5m": round(load5, 2),
        "mem_used_mb": mem_used_mb,
        "mem_total_mb": mem_total_mb,
        "cpu_mhz": get_real_cpu_mhz()
    }

def get_pid_and_log(port, tag):
    pid_info = "NOT_RUNNING"
    try:
        out = subprocess.check_output(["ps", "-ef"], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            if tag in line and "ps -ef" not in line:
                parts = line.split()
                if len(parts) > 1:
                    pid_info = f"PID {parts[1]}"
                    break
    except Exception:
        pass
    log_dir = os.path.join(os.getenv("PREFIX", "/data/data/com.termux/files/usr"), "tmp")
    log_tail = "No active log file"
    for p in sorted(glob.glob(os.path.join(log_dir, "*")), key=os.path.getmtime, reverse=True)[:8]:
        if os.path.isfile(p) and (str(port) in p or "llama" in p or "shell" in p):
            try:
                with open(p, "r", errors="ignore") as f:
                    lines = [ln.strip() for ln in f.read()[-600:].splitlines() if ln.strip()]
                    if lines:
                        log_tail = lines[-1][:110]
                        break
            except Exception:
                pass
    return pid_info, log_tail

def get_pentagon_telemetry():
    wings = []
    for idx, (name, port, tag) in enumerate(SERVICES):
        up = probe_port(port)
        pid, log_tail = get_pid_and_log(port, tag)
        wings.append({
            "id": idx,
            "name": name,
            "port": port,
            "online": up,
            "pid": pid,
            "log": log_tail,
            "color": "#00f5d4" if up else "#ff3b6b"
        })
    return {"ts": int(time.time()), "host": get_real_host_stats(), "wings": wings}

if __name__ == "__main__":
    print(json.dumps(get_pentagon_telemetry(), indent=2))

def run_nl_hud_prompt(query):
    import urllib.request
    dangerous = ("rm ", "rm -", "pkill", "kill ", "dd ", "mkfs", "> /dev", "chmod -R", "shutdown", "reboot")
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "Empty prompt"}
    prompt = "Translate this into ONE safe Termux bash command. Output ONLY the raw command, no markdown:\n" + q
    payload = {"messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 120}
    try:
        req = urllib.request.Request(
            "http://localhost:8085/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            res = json.loads(r.read().decode("utf-8"))
        cmd = res.get("choices", ()).pop(0).get("message", {}).get("content", "").strip().strip("`")
        if cmd.startswith("bash\n"):
            cmd = cmd[5:].strip()
    except Exception as e:
        return {"ok": False, "error": f"llama-server (:8085) offline: {e}"}

    if any(tok in cmd for tok in dangerous):
        return {"ok": False, "blocked": True, "cmd": cmd, "output": "BLOCKED: Destructive command requires Termux [y/N] confirmation."}

    try:
        out = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True, timeout=12)
        return {"ok": True, "cmd": cmd, "output": out[-900:] if out else "(no output)"}
    except subprocess.CalledProcessError as e:
        return {"ok": False, "cmd": cmd, "output": (e.output or str(e))[-900:]}
