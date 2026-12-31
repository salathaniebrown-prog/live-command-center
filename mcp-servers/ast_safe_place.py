#!/data/data/com.termux/files/usr/bin/python3
import ast, pathlib, subprocess

REPO = pathlib.Path.home() / "projects/GIT-BASH"
TARGET = REPO / "mcp-servers/chronicles_v13_8355.py"

commits = subprocess.check_output(
    ["git", "-C", str(REPO), "log", "--format=%H", "-n", "15", "--", "mcp-servers/chronicles_v13_8355.py"],
    text=True
).splitlines()

clean_src = None
for sha in commits:
    blob = subprocess.check_output(["git", "-C", str(REPO), "show", f"{sha}:mcp-servers/chronicles_v13_8355.py"], text=True)
    try:
        ast.parse(blob)
        clean_src = blob
        print(f"[AST-OK] Found last valid commit: {sha[:8]}")
        break
    except SyntaxError:
        continue

if not clean_src:
    raise SystemExit("[ERR] No valid commit found in last 15 revisions")

if "import ksm_grafana_addon" not in clean_src:
    clean_src = "import sys, os\nsys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH/mcp-servers'))\nimport ksm_grafana_addon\n" + clean_src

tree = ast.parse(clean_src)
lines = clean_src.splitlines(keepends=True)
inserts = {}

for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in ("do_GET", "do_POST") and node.body:
        first_stmt = node.body[0]
        ind = " " * first_stmt.col_offset
        fn = "handle_get" if node.name == "do_GET" else "handle_post"
        if f"ksm_grafana_addon.{fn}" not in clean_src:
            inserts[first_stmt.lineno - 1] = f"{ind}if ksm_grafana_addon.{fn}(self): return\n"

out = []
for idx, line in enumerate(lines):
    if idx in inserts:
        out.append(inserts[idx])
    out.append(line)

final_src = "".join(out)
ast.parse(final_src)
TARGET.write_text(final_src)
print("[AST-VERIFIED] Injected ksm_grafana_addon hooks into chronicles_v13_8355.py")
