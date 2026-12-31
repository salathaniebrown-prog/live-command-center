import gzip, hashlib, json, os, shutil, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
ARCHIVE_DIR = BASE / ".ledger_archive"
ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
MAX_BYTES = 1_500_000  # ~5,000 JSONL entries

def tail_last_line(p: Path) -> dict:
    if not p.exists() or p.stat().st_size == 0:
        return {}
    with p.open("rb") as f:
        f.seek(0, os.SEEK_END)
        end = f.tell()
        pos = max(0, end - 4096)
        f.seek(pos)
        lines = [l for l in f.read().splitlines() if l.strip()]
        if not lines:
            return {}
        try:
            return json.loads(lines[-1].decode("utf-8", errors="ignore"))
        except Exception:
            return {}

def rotate_if_needed(p: Path) -> dict:
    if not p.exists() or p.stat().st_size < MAX_BYTES:
        return {"rotated": False, "file": p.name}
    last = tail_last_line(p)
    ts = int(time.time())
    gz_path = ARCHIVE_DIR / f"{p.stem}_{ts}.jsonl.gz"
    raw = p.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    with gzip.open(gz_path, "wb") as gz:
        gz.write(raw)
    seed = {
        "seq": int(last.get("seq", 0)) + 1,
        "epoch": ts,
        "rollover_from": gz_path.name,
        "archive_sha256": sha,
        "hmac_sig": last.get("hmac_sig", "GENESIS"),
        "cryptographic_proof": last.get("cryptographic_proof", "GENESIS"),
    }
    p.write_text(json.dumps(seed) + "\n")
    archives = sorted(ARCHIVE_DIR.glob(f"{p.stem}_*.jsonl.gz"))
    for old in archives[:-20]:
        old.unlink(missing_ok=True)
    return {"rotated": True, "archive": gz_path.name, "sha256": sha[:16]}

def sweep_ledgers() -> list:
    return [rotate_if_needed(BASE / name) for name in ("mesh_telemetry_ledger.jsonl", "sat_proof_ledger.jsonl")]

if __name__ == "__main__":
    print(json.dumps(sweep_ledgers(), indent=2))
