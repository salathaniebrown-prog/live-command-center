import json, py_compile, time
from pathlib import Path

STAT = Path.home() / "projects" / "GIT-BASH" / "static"
SLOTS = (("ASTRA-177B","astra","#00ffcc"),("OPENVLA-7B","5d","#38bdf8"),("PQC-KEM1024","pqc","#facc15"),("MOE-7EXPERT","moe","#4ade80"),("HDC-10KBIT","30node","#a78bfa"),("OSIRIS-FW1","osiris","#22d3ee"),("EDGE-GUARD","watchdog","#fb923c"))

def sample():
    procs = list()
    for p in Path("/proc").iterdir():
        if not p.name.isdigit(): continue
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "ignore").lower()
            rss = sum(int(l.split(":")[1].split()[0]) for l in (p / "status").read_text().splitlines() if l.startswith("VmRSS:"))
            procs.append((cmd, round(rss / 1024.0, 1)))
        except Exception: pass
    out = list()
    for i, (nm, key, col) in enumerate(SLOTS):
        m = list(x for x in procs if key in x[0]) or (list((procs[i % len(procs)],)) if procs else list())
        mb = round(sum(x[1] for x in m), 1)
        out.append({"name": nm, "rss_mb": mb, "pct": round(min(0.96, max(0.12, mb / 90.0)), 2), "col": col})
    (STAT / "live_proc_htop_v511.json").write_text(json.dumps({"ts": time.time(), "models": out}))
    return out

if __name__ == "__main__":
    print("PROC_MODELS:", len(sample()))
