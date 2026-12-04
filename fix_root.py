import pathlib
p = pathlib.Path.home() / "live-command-center/pc_server.py"
s = p.read_text("utf-8")
target = "        if self.path.startswith(\"/p/\"):"
hook = """        if self.path in ("/", "/pc", "/cockpit", "/index.html") or self.path.startswith("/?"):
            self._send(200, UI_PATH.read_text("utf-8"), "text/html; charset=utf-8")
            return
        if self.path.startswith("/p/"):"""
if "self._send(200, UI_PATH.read_text(\"utf-8\"), \"text/html; charset=utf-8\")" not in s:
    s = s.replace(target, hook, 1)
    p.write_text(s, "utf-8")
print("[OK] Root HTML route locked")
