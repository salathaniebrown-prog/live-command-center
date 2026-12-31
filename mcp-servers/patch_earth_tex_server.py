from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/earth_blue_marble.jpg" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/earth_blue_marble.jpg\n")

m3d = base / "mesh_3d.py"
txt = m3d.read_text()
if "/earth.jpg" not in txt:
    txt = txt.replace(
        "from satellite_flock_cam import compute_flock_state, OUTBOX as ALSTRA_OUTBOX",
        "from satellite_flock_cam import compute_flock_state, OUTBOX as ALSTRA_OUTBOX\nfrom nasa_gibs_earth import fetch_nasa_gibs_earth, TEX_PATH as EARTH_TEX",
    )
    txt = txt.replace(
        'if self.path == "/hud.js": return self.send_raw((BASE / "hud.js").read_bytes(), "application/javascript; charset=utf-8")',
        'if self.path == "/hud.js": return self.send_raw((BASE / "hud.js").read_bytes(), "application/javascript; charset=utf-8")\n        if self.path == "/earth.jpg":\n            if not EARTH_TEX.exists(): fetch_nasa_gibs_earth()\n            return self.send_raw(EARTH_TEX.read_bytes(), "image/jpeg") if EARTH_TEX.exists() else self.send_raw(b"", "image/jpeg", 404)',
    )
    m3d.write_text(txt)
    print("MESH3D_EARTH_TEX_ROUTE_PATCHED")
