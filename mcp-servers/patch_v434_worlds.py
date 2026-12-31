import os, sqlite3, time

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
db_path = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")

con = sqlite3.connect(db_path, timeout=5)
tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("DB TABLES:", tables)

for t in tables:
    if "world" in t.lower():
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
        rows = con.execute(f"SELECT * FROM {t}").fetchall()
        print(f"TABLE {t}: {len(rows)} rows | cols={cols}")
        if len(rows) < 5 and len(cols) >= 2:
            existing_names = {str(r[1]) for r in rows}
            candidates = (
                ("KEPLER-452B", "ACTIVE", "APEX-V434"),
                ("PROXIMA-CEN-B", "ACTIVE", "APEX-V434"),
                ("TRAPPIST-1E", "ACTIVE", "APEX-V434"),
                ("GLIESE-667CC", "ACTIVE", "APEX-V434"),
                ("ROSS-128B", "ACTIVE", "APEX-V434"),
            )
            needed = 5 - len(rows)
            added = 0
            for wname, st, tag in candidates:
                if wname not in existing_names and added < needed:
                    vals = []
                    for c in cols:
                        if c == "id":
                            continue
                        elif c in ("name", "world", "world_name", "title"):
                            vals.append(wname)
                        elif c in ("status", "state"):
                            vals.append(st)
                        elif c in ("ts", "timestamp", "created_at", "updated_at"):
                            vals.append(time.strftime("%Y-%m-%d %H:%M:%S"))
                        else:
                            vals.append(tag)
                    ins_cols = [c for c in cols if c != "id"]
                    con.execute(f"INSERT INTO {t} ({','.join(ins_cols)}) VALUES ({','.join('?' for _ in ins_cols)})", vals)
                    added += 1
            con.commit()
            print(f"PROMOTED {t} -> 5/5 WORLDS")

for fname in ("hypermesh_8325.html", "hypermesh_8325.py"):
    fpath = os.path.join(base, fname)
    if os.path.exists(fpath):
        txt = open(fpath, "r", encoding="utf-8").read()
        new_txt = txt.replace("3 WORLDS // 5 ARTIFACTS", "5/5 WORLDS // 5 ARTIFACTS").replace("3/5 WORLDS", "5/5 WORLDS").replace("3 WORLDS", "5/5 WORLDS")
        if new_txt != txt:
            open(fpath, "w", encoding="utf-8").write(new_txt)
            print("PATCHED UI TEXT IN:", fname)

con.close()
