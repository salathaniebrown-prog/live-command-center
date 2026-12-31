import glob, json, os, re, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
USDA_OUT = os.path.join(BASE_DIR, "reports", "astra_v668_live_overlay.usda")

def scan_scripts():
    found = {}
    for path in sorted(glob.glob(os.path.join(BASE_DIR, "mcp-servers", "*.py"))):
        fn = os.path.basename(path)
        m = re.search(r"(8\d{3}|11434)", fn)
        if not m:
            txt = open(path, "r", encoding="utf-8", errors="ignore").read(2000)
            m = re.search(r"\bPORT\s*=\s*(8\d{3}|11434)\b", txt)
        if m:
            found[int(m.group(1))] = (f"mcp-servers/{fn}", f"[{fn[0]}]{fn[1:]}", fn.replace(".py", ".log"))
    return found

def export_usda(snap):
    ts = snap.get("timestamp", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    lines = [
        '#usda 1.0', '(', f'    doc = "ASTRA v668 Live Overlay ({ts})"', '    upAxis = "Y"', ')',
        'def Xform "ASTRA_V668_LIVE_MESH" (kind = "assembly") {',
        f'    custom int online_ports = {snap.get("online_ports", 0)}',
        f'    custom int total_matrix = {snap.get("total_matrix", 0)}'
    ]
    for n in snap.get("nodes", []):
        p = f'PORT_{n["port"]}_{re.sub(r"[^A-Za-z0-9_]", "_", n["role"])}'
        lines += [f'    def Scope "{p}" {{ custom int port = {n["port"]}; custom bool online = {"true" if n["online"] else "false"} }}']
    lines.append('}')
    open(USDA_OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return USDA_OUT
