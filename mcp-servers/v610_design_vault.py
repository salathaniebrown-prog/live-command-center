import time, json, sqlite3
from pathlib import Path

DB_PATH = Path.home() / "projects" / "GIT-BASH" / "astra_kernel_wal.db"

def _conn():
    c = sqlite3.connect(str(DB_PATH))
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("CREATE TABLE IF NOT EXISTS design_nodes (id INTEGER PRIMARY KEY, ts INTEGER, spec TEXT, kind TEXT, color INTEGER, x REAL, y REAL, z REAL);")
    return c

def list_design_nodes():
    c = _conn()
    cur = c.cursor()
    cur.execute("SELECT id, spec, kind, color, x, y, z FROM design_nodes ORDER BY id ASC;")
    rows = [
        {"id": r[0], "spec": r[1], "kind": r[2], "color": r[3], "x": r[4], "y": r[5], "z": r[6]}
        for r in cur.fetchall()
    ]
    c.close()
    return {"nodes": rows}

def save_design_node(payload):
    c = _conn()
    c.execute(
        "INSERT INTO design_nodes (ts, spec, kind, color, x, y, z) VALUES (?, ?, ?, ?, ?, ?, ?);",
        (
            int(time.time()),
            str(payload.get("spec", "NODE"))[:80],
            str(payload.get("kind", "box"))[:16],
            int(payload.get("color", 0x00ffd5)),
            float(payload.get("x", 1.9)),
            float(payload.get("y", 1.25)),
            float(payload.get("z", 0.0)),
        )
    )
    c.commit()
    c.close()
    return list_design_nodes()

def clear_design_nodes():
    c = _conn()
    c.execute("DELETE FROM design_nodes;")
    c.commit()
    c.close()
    return {"nodes": []}
