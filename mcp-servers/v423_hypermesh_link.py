import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.html"
html = p.read_text()

if "v423-hm-btn" not in html:
    lt = chr(60)
    btn = (
        f'{lt}a id="v423-hm-btn" href="http://localhost:8325/?v=420" target="_blank" '
        f'style="background:#0f766e;color:#ecfdf5;text-decoration:none;padding:5px 12px;'
        f'border-radius:4px;font-weight:bold;font-family:Calibri,sans-serif;">'
        f'OPEN :8325 HYPER-MESH{lt}/a>'
    )
    html = html.replace('id="v422-wal-btn"', 'id="v422-wal-btn"')
    target = 'EXPORT WAL SNAPSHOT' + lt + '/button>'
    if target in html:
        html = html.replace(target, target + btn, 1)
        p.write_text(html)
        print("PATCHED_V423_HYPERMESH_LINK")
