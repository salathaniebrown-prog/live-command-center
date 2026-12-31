import pathlib

BASE = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
PY_FILE = BASE / "hypermesh_8325.py"
HTML_FILE = BASE / "hypermesh_8325.html"

src = PY_FILE.read_text()
if "/api/v377/ports" not in src:
    port_route = '''
        if self.path.startswith("/api/v377/ports"):
            self._send_json(200, {
                "active_build": "v377",
                "upgrades": {
                    "v374_meshy7_pbr": {"primary_port": 8325, "mesh_bus_port": 8321, "route": "/api/v374/meshy7"},
                    "v375_meshopt_quant14b": {"primary_port": 8325, "mesh_bus_port": 8321, "route": "/api/v375/meshopt"},
                    "v376_overdraw_zsort": {"primary_port": 8325, "ros2_twin_port": 8310, "route": "/api/v376/overdraw"},
                    "v377_cam30_reindex": {"primary_port": 8325, "mesh_bus_port": 8321, "route": "/api/v377/ports"}
                }
            })
            return
'''
    src = src.replace('if self.path.startswith("/api/v376/overdraw"):', port_route + '\n        if self.path.startswith("/api/v376/overdraw"):')
    PY_FILE.write_text(src)

html = HTML_FILE.read_text()
if "v377-port-map" not in html:
    lt, gt = chr(60), chr(62)
    port_strip = (
        f"{lt}div id='v377-port-map' style='margin-top:4px;font-size:10px;color:#b2ebf2;border-top:1px solid rgba(0,240,255,0.25);padding-top:3px'{gt}"
        "v374 :8325/:8321 | v375 :8325 | v376 :8325/:8310 | v377 :8325"
        f"{lt}/div{gt}"
    )
    html = html.replace("v375 MESHOPT GPU</strong>", "v375-377 GPU [:8325]</strong>")
    html = html.replace("ACMR: -- | Stride: 32B->14B</div>", "ACMR: -- | Stride: 32B->14B</div>" + port_strip)
    HTML_FILE.write_text(html)
print("v377 port map patched.")
