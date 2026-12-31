import pathlib

base = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
lt = chr(60)
btn = (
    f'{lt}a id="v424-v13-btn" href="http://localhost:8355/" target="_blank" '
    f'style="background:#0284c7;color:#f0f9ff;text-decoration:none;padding:3px 10px;'
    f'margin-left:8px;border-radius:4px;font-weight:bold;font-size:12px;'
    f'font-family:Calibri,sans-serif;">OPEN :8355 CHRONICLES V13{lt}/a>'
)

patched = False
for fname in ("hypermesh_8325.html", "hypermesh_8325.py"):
    fp = base / fname
    if not fp.exists():
        continue
    txt = fp.read_text()
    if "v424-v13-btn" in txt:
        print(f"ALREADY_PATCHED_{fname}")
        patched = True
        break
    if "// :8325" in txt:
        txt = txt.replace("// :8325", "// :8325" + btn, 1)
        fp.write_text(txt)
        print(f"PATCHED_V424_{fname}")
        patched = True
        break
    elif ":8325" in txt:
        txt = txt.replace(":8325", ":8325" + btn, 1)
        fp.write_text(txt)
        print(f"PATCHED_V424_{fname}")
        patched = True
        break

if not patched:
    print("WARN_NO_8325_MARKER")
