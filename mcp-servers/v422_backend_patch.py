import pathlib, re

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.py"
txt = p.read_text()

if "/api/v13/log_tail" not in txt:
    imports = "import os, time, json, glob, sqlite3, shutil\n"
    txt = imports + txt

    handler_code = '''
def v422_handle_get(path, query_dict):
    prefix_tmp = os.path.join(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"), "tmp")
    root_dir = os.path.expanduser("~/projects/GIT-BASH")
    if path == "/api/v13/log_tail":
        port = re.sub(r"[^0-9]", "", query_dict.get("port", "8355")) or "8355"
        matches = sorted(glob.glob(os.path.join(prefix_tmp, f"astra_*{port}*.log")))
        if not matches:
            matches = sorted(glob.glob(os.path.join(prefix_tmp, "astra_*.log")))
        lines = []
        active_file = os.path.basename(matches[0]) if matches else "none"
        if matches:
            try:
                with open(matches[0], "r", errors="replace") as f:
                    lines = f.read().splitlines()[-28:]
            except Exception as e:
                lines = [f"READ_ERR: {e}"]
        return 200, json.dumps({"ok": True, "port": port, "file": active_file, "lines": lines})
    if path == "/api/v13/wal_snapshot":
        src_db = os.path.join(root_dir, "astra_v343_worlds.db")
        snap_dir = os.path.join(root_dir, "backups")
        os.makedirs(snap_dir, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        dst_db = os.path.join(snap_dir, f"astra_v343_worlds_v422_{ts}.db")
        try:
            src = sqlite3.connect(src_db)
            dst = sqlite3.connect(dst_db)
            src.backup(dst)
            dst.close()
            src.close()
            snaps = sorted(glob.glob(os.path.join(snap_dir, "astra_v343_worlds_v422_*.db")))
            for old in snaps[:-5]:
                os.remove(old)
            kb = round(os.path.getsize(dst_db) / 1024.0, 1)
            return 200, json.dumps({"ok": True, "snapshot": os.path.basename(dst_db), "size_kb": kb})
        except Exception as e:
            return 500, json.dumps({"ok": False, "error": str(e)})
    return None
'''
    txt = txt.replace("class ", handler_code + "\nclass ", 1)
    hook = '''
        _v422_res = v422_handle_get(parsed.path, dict(urllib.parse.parse_qsl(parsed.query)))
        if _v422_res is not None:
            self.send_response(_v422_res[0])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_v422_res[1].encode())
            return
'''
    if "parsed = urllib.parse.urlparse(self.path)" in txt:
        txt = txt.replace("parsed = urllib.parse.urlparse(self.path)", "parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    elif "def do_GET(self):" in txt:
        txt = txt.replace("def do_GET(self):", "def do_GET(self):\n        import urllib.parse\n        parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    p.write_text(txt)
    print("PATCHED_BACKEND_V422")
else:
    print("ALREADY_PATCHED_BACKEND")
