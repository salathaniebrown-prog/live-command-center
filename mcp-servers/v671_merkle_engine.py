import hashlib, sqlite3

def compute_merkle_root(db_path):
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT sha256 FROM ledger ORDER BY rowid ASC").fetchall()
    conn.close()
    leaves = [r[0] for r in rows if r and r[0]]
    if not leaves:
        return {"count": 0, "merkle_root": hashlib.sha256(b"ASTRA-GENESIS").hexdigest()}
    level = list(leaves)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        nxt = []
        for i in range(0, len(level), 2):
            pair = (level[i] + level[i + 1]).encode("utf-8")
            nxt.append(hashlib.sha256(pair).hexdigest())
        level = nxt
    return {"count": len(leaves), "merkle_root": level[0]}
