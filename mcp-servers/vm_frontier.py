import difflib, gc, hashlib, json, shutil, sqlite3, time
from pathlib import Path
from vm_index import DB_PATH, SCAN_ROOTS, WRITE_Q

HOME = Path.home()
CAPSULE_DIR = HOME / ".astra_backups/vm_time_capsules"
CAPSULE_DIR.mkdir(parents=True, exist_ok=True)
REPOS = [
    HOME / "projects/GIT-BASH",
    HOME / "astra-enterprise-core",
    HOME / "alstra-workspace/live-command-center",
    HOME / "mesh3d_live/live-command-center",
]
CORE_FILES = ("vm_index.py", "vm_exec.py", "vm_telemetry.py", "vm_frontier.py", "vm_ui.html", "server.py", "start.sh")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

def inspect_project(name):
    for root in SCAN_ROOTS:
        target = root / name
        if target.is_dir():
            items = []
            for f in sorted(target.rglob("*"))[:60]:
                if f.is_file():
                    items.append({"rel": str(f.relative_to(target)), "bytes": f.stat().st_size, "sha": sha256_file(f)})
            return {"ok": True, "project": name, "root": str(target), "count": len(items), "files": items}
    return {"ok": False, "error": f"Project not found: {name}"}

def list_capsules():
    caps = sorted([d for d in CAPSULE_DIR.iterdir() if d.is_dir()], key=lambda d: d.stat().st_mtime, reverse=True)
    out = []
    for d in caps[:30]:
        parts = d.name.split("_")
        ts = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else int(d.stat().st_mtime)
        seal = parts[2] if len(parts) > 2 else "unknown"
        files = sum(1 for f in d.iterdir() if f.is_file())
        out.append({"name": d.name, "ts": ts, "seal": seal, "files": files})
    return {"ok": True, "capsules": out}

def build_forensic_receipt(target_name):
    cap = CAPSULE_DIR / target_name
    if not cap.is_dir():
        return {"ok": False, "error": f"Capsule not found: {target_name}"}
    manifest = {}
    for f in sorted(cap.iterdir()):
        if f.is_file():
            full_sha = hashlib.sha256(f.read_bytes()).hexdigest()
            manifest[f.name] = {"bytes": f.stat().st_size, "sha256": full_sha}
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    return {
        "ok": True,
        "schema": "ASTRA_FRONTIER_FORENSIC_V1",
        "capsule": target_name,
        "issued_ts": round(time.time(), 3),
        "node": "GREENSBORO-01",
        "repos_verified": [r.name for r in REPOS if r.exists()],
        "file_count": len(manifest),
        "receipt_sha256": digest,
        "manifest": manifest
    }

def build_forensic_csv(target_name):
    rec = build_forensic_receipt(target_name)
    if not rec.get("ok"):
        return rec
    rows = ["capsule,issued_ts,node,file,bytes,sha256,receipt_sha256"]
    for fn, meta in rec["manifest"].items():
        rows.append(f'{rec["capsule"]},{rec["issued_ts"]},{rec["node"]},{fn},{meta["bytes"]},{meta["sha256"]},{rec["receipt_sha256"]}')
    return {"ok": True, "capsule": target_name, "csv": "\n".join(rows) + "\n"}

def diff_capsule(target_name):
    cap = CAPSULE_DIR / target_name
    live = HOME / "projects/GIT-BASH/mcp-servers"
    if not cap.is_dir():
        return {"ok": False, "error": f"Capsule not found: {target_name}"}
    diffs = []
    for fn in CORE_FILES:
        cf, lf = cap / fn, live / fn
        if not cf.exists() and not lf.exists():
            continue
        c_lines = cf.read_text(errors="replace").splitlines() if cf.exists() else []
        l_lines = lf.read_text(errors="replace").splitlines() if lf.exists() else []
        if c_lines == l_lines:
            continue
        ud = list(difflib.unified_diff(l_lines, c_lines, fromfile=f"LIVE/{fn}", tofile=f"CAPSULE/{fn}", n=1))
        diffs.append({"file": fn, "lines": ud[:40]})
    return {"ok": True, "capsule": target_name, "changed_files": len(diffs), "diffs": diffs}

def frontier_sync_and_audit(mode="manual"):
    src = HOME / "projects/GIT-BASH/mcp-servers"
    hashes = {fn: sha256_file(src / fn) for fn in CORE_FILES if (src / fn).exists()}
    seal = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    synced = []
    for repo in REPOS[1:]:
        dst = repo / "mcp-servers"
        dst.mkdir(parents=True, exist_ok=True)
        for fn in hashes:
            shutil.copy2(src / fn, dst / fn)
        synced.append(repo.name)

    cap = CAPSULE_DIR / f"capsule_{int(time.time())}_{seal}"
    if not any(CAPSULE_DIR.glob(f"*_{seal}")):
        cap.mkdir(parents=True, exist_ok=True)
        for fn in hashes:
            shutil.copy2(src / fn, cap / fn)

    gc.collect()
    res = {"ok": True, "mode": mode, "frontier_seal": seal, "repos_synced": synced, "files_verified": len(hashes)}
    WRITE_Q.put((time.time(), 8355, f"frontier.{mode}", json.dumps(res)[:256]))
    return res

def rollback_capsule(target_name=""):
    caps = sorted([d for d in CAPSULE_DIR.iterdir() if d.is_dir()], key=lambda d: d.stat().st_mtime, reverse=True)
    if not caps:
        return {"ok": False, "error": "No time-travel capsules found"}
    target_cap = CAPSULE_DIR / target_name if target_name else (caps[1] if len(caps) > 1 else caps[0])
    if not target_cap.is_dir():
        return {"ok": False, "error": f"Capsule not found: {target_name}"}
    restored = []
    for repo in REPOS:
        dst = repo / "mcp-servers"
        dst.mkdir(parents=True, exist_ok=True)
        for f in target_cap.iterdir():
            if f.is_file():
                shutil.copy2(f, dst / f.name)
                if f.name not in restored:
                    restored.append(f.name)
    res = {"ok": True, "restored_capsule": target_cap.name, "files": len(restored)}
    WRITE_Q.put((time.time(), 8355, "frontier.rollback", json.dumps(res)[:256]))
    return res

def archive_wal_logs():
    if not DB_PATH.exists():
        return {"ok": False, "error": "DB missing"}
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    cur = conn.execute("DELETE FROM telemetry_events WHERE id NOT IN (SELECT id FROM telemetry_events ORDER BY id DESC LIMIT 25);")
    pruned = cur.rowcount
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    conn.commit()
    conn.close()
    gc.collect()
    return {"ok": True, "pruned_rows": pruned, "retained": 25}
