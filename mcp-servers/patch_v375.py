import pathlib

BASE = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
PY_FILE = BASE / "hypermesh_8325.py"
HTML_FILE = BASE / "hypermesh_8325.html"

src = PY_FILE.read_text()
if "/api/v375/meshopt" not in src:
    src = "from meshopt_v375 import optimize_vertex_fetch_and_quantize\nimport numpy as np\n" + src
    handler = '''
        if self.path.startswith("/api/v375/meshopt"):
            rng = np.random.default_rng(375)
            n_v = 4096
            pos = rng.uniform(-2.0, 2.0, size=(n_v, 3)).astype(np.float32)
            nrm = rng.normal(0.0, 1.0, size=(n_v, 3)).astype(np.float32)
            uvs = rng.uniform(0.0, 1.0, size=(n_v, 2)).astype(np.float32)
            idx = rng.integers(0, n_v, size=(n_v * 6,), dtype=np.int32)
            self._send_json(200, optimize_vertex_fetch_and_quantize(pos, nrm, uvs, idx))
            return
'''
    src = src.replace('if self.path.startswith("/api/v374/meshy7"):', handler + '\n        if self.path.startswith("/api/v374/meshy7"):')
    PY_FILE.write_text(src)

html = HTML_FILE.read_text()
if "v375-meshopt-hud" not in html:
    lt, gt = chr(60), chr(62)
    hud = (
        f"{lt}div id='v375-meshopt-hud' style='position:fixed;bottom:52px;right:12px;z-index:9999;"
        f"background:rgba(10,16,24,0.92);border:1px solid #00f0ff;border-radius:6px;padding:8px 10px;"
        f"color:#e0f7fa;font:11px monospace;max-width:270px'{gt}"
        f"{lt}div style='display:flex;justify-content:space-between;align-items:center;gap:8px'{gt}"
        f"{lt}strong style='color:#00f0ff'{gt}v375 MESHOPT GPU{lt}/strong{gt}"
        f"{lt}button onclick='runMeshoptV375()' style='background:#00f0ff;color:#051018;border:0;"
        f"border-radius:4px;padding:2px 7px;font-weight:bold;cursor:pointer'{gt}OPT PASS{lt}/button{gt}"
        f"{lt}/div{gt}"
        f"{lt}div id='v375-meshopt-out' style='margin-top:5px;color:#80deea'{gt}ACMR: -- | Stride: 32B-{gt}14B{lt}/div{gt}"
        f"{lt}/div{gt}\n"
        f"{lt}script{gt}\n"
        "async function runMeshoptV375(){\n"
        "  const out = document.getElementById('v375-meshopt-out');\n"
        "  out.textContent = 'Running Tipsify + Oct16...';\n"
        "  const r = await fetch('/api/v375/meshopt');\n"
        "  const d = await r.json();\n"
        "  const metrics = Array.of(\n"
        "    'ACMR ' + d.acmr_before + '->' + d.acmr_after,\n"
        "    'BW -' + d.bandwidth_reduction_pct + '%',\n"
        "    d.stride_after_bytes + 'B/v (' + d.elapsed_ms + 'ms)'\n"
        "  );\n"
        "  out.textContent = metrics.join(' | ');\n"
        "}\n"
        f"{lt}/script{gt}\n"
    )
    HTML_FILE.write_text(html.replace("<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>", hud + "</body>"))
print("v375 patch complete.")