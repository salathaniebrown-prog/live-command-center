from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
m3d = base / "mesh_3d.py"
txt = m3d.read_text()

if "/api/doctor" not in txt:
    txt = txt.replace(
        "from nasa_gibs_earth import fetch_nasa_gibs_earth, TEX_PATH as EARTH_TEX",
        "from nasa_gibs_earth import fetch_nasa_gibs_earth, TEX_PATH as EARTH_TEX\nfrom stack_doctor import run_full_doctor",
    )
    txt = txt.replace(
        'if self.path == "/api/public_key":',
        'if self.path == "/api/doctor":\n            return self.send_raw(json.dumps(run_full_doctor()).encode(), "application/json")\n        if self.path == "/api/public_key":',
    )
    m3d.write_text(txt)
    print("DOCTOR_ENDPOINT_PATCHED")
