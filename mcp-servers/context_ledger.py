import hashlib, hmac, json, os, platform, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
LEDGER_FILE = BASE / "mesh_telemetry_ledger.jsonl"
CTX_FILE = BASE / "context_telemetry.json"
KEY_FILE = BASE / ".ledger_hmac.key"

def _get_key() -> bytes:
    if not KEY_FILE.exists():
        KEY_FILE.write_bytes(os.urandom(32))
        os.chmod(KEY_FILE, 0o600)
    return KEY_FILE.read_bytes()

def get_context_metrics() -> dict:
    mem_total_mb, mem_avail_mb = 0, 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_total_mb = int(line.split()[1]) // 1024
            elif line.startswith("MemAvailable:"):
                mem_avail_mb = int(line.split()[1]) // 1024
    except Exception:
        pass
    load_1m = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else 0.0
    return {
        "host": platform.node() or "termux-node",
        "arch": platform.machine(),
        "load_1m": load_1m,
        "mem_avail_mb": mem_avail_mb,
        "mem_total_mb": mem_total_mb,
    }

def record_ledger(snapshot: dict) -> dict:
    wd_file = BASE / "watchdog_sync_state.json"
    wd = json.loads(wd_file.read_text()) if wd_file.exists() else {}
    prev_sig = "GENESIS"
    seq = 1
    from log_rotator import tail_last_line, rotate_if_needed
    rotate_if_needed(LEDGER_FILE)
    last = tail_last_line(LEDGER_FILE)
    if last:
        seq = int(last.get("seq", 0)) + 1
        prev_sig = last.get("hmac_sig", last.get("cryptographic_proof", "GENESIS"))

    entry = {
        "seq": seq,
        "epoch": int(time.time()),
        "prev_sig": prev_sig,
        "context": get_context_metrics(),
        "watchdog": {
            "tracked": wd.get("tracked_count", 0),
            "healed": wd.get("healed", []),
            "restored": wd.get("restored", []),
        },
        "payload_mesh": {
            "online": snapshot.get("online", 0),
            "total": snapshot.get("total", 0),
            "json_count": len(snapshot.get("jsons", {})),
            "manifest_sha256": snapshot.get("manifest", {}).get("manifest_sha256", ""),
        },
    }
    raw = json.dumps(entry, sort_keys=True).encode("utf-8")
    entry["hmac_sig"] = hmac.new(_get_key(), raw, hashlib.sha256).hexdigest()

    with LEDGER_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    CTX_FILE.write_text(json.dumps(entry, indent=2) + "\n")
    return entry

if __name__ == "__main__":
    snap_p = BASE / "mesh_snapshot.json"
    s = json.loads(snap_p.read_text()) if snap_p.exists() else {}
    print(json.dumps(record_ledger(s), indent=2))
