import pathlib

base = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"

helper_fn = '''
def v428_handle_get(path):
    if path != "/api/v428/latest_directive":
        return None
    import os, json, sqlite3
    db_path = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")
    res = {"ok": True, "id": 0, "ts": "--", "directive": "STANDBY // AWAITING :8355 MISSION BUS", "online_count": 0}
    try:
        con = sqlite3.connect(db_path, timeout=1.5)
        con.execute("CREATE TABLE IF NOT EXISTS v427_mission_bus (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, directive TEXT, online_count INTEGER)")
        row = con.execute("SELECT id, ts, directive, online_count FROM v427_mission_bus ORDER BY id DESC LIMIT 1").fetchone()
        con.close()
        if row:
            res = {"ok": True, "id": row[0], "ts": row[1], "directive": row[2], "online_count": row[3]}
    except Exception as e:
        res["err"] = str(e)
    return 200, json.dumps(res)
'''

hook = '''
        _v428_res = v428_handle_get(parsed.path)
        if _v428_res is not None:
            self.send_response(_v428_res[0])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_v428_res[1].encode())
            return
'''

for fname in ("hypermesh_8325.py", "astra_master_8350.py"):
    fp = base / fname
    if not fp.exists():
        print(f"SKIP_MISSING_{fname}")
        continue
    txt = fp.read_text()
    if "/api/v428/latest_directive" in txt:
        print(f"ALREADY_PATCHED_{fname}")
        continue
    if "class " in txt:
        txt = txt.replace("class ", helper_fn + "\nclass ", 1)
    else:
        txt = helper_fn + "\n" + txt
    if "parsed = urllib.parse.urlparse(self.path)" in txt:
        txt = txt.replace("parsed = urllib.parse.urlparse(self.path)", "parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    elif "def do_GET(self):" in txt:
        txt = txt.replace("def do_GET(self):", "def do_GET(self):\n        import urllib.parse\n        parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    fp.write_text(txt)
    print(f"PATCHED_V428_BACKEND_{fname}")
