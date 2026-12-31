from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/.ledger_archive/" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/.ledger_archive/\n")

cl_p = base / "context_ledger.py"
txt = cl_p.read_text()
old_block = """    if LEDGER_FILE.exists():
        lines = [l for l in LEDGER_FILE.read_text().splitlines() if l.strip()]
        seq = len(lines) + 1
        if lines:
            try:
                prev_sig = json.loads(lines[-1]).get("hmac_sig", "GENESIS")
            except Exception:
                pass"""
new_block = """    from log_rotator import tail_last_line, rotate_if_needed
    rotate_if_needed(LEDGER_FILE)
    last = tail_last_line(LEDGER_FILE)
    if last:
        seq = int(last.get("seq", 0)) + 1
        prev_sig = last.get("hmac_sig", last.get("cryptographic_proof", "GENESIS"))"""

if old_block in txt:
    cl_p.write_text(txt.replace(old_block, new_block))
    print("O1_LEDGER_PATCHED")
