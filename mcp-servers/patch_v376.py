import pathlib

BASE = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
PY_FILE = BASE / "hypermesh_8325.py"
HTML_FILE = BASE / "hypermesh_8325.html"

src = PY_FILE.read_text()
if "/api/v376/overdraw" not in src:
    src = "from overdraw_v376 import optimize_overdraw_clusters\n" + src
    handler = '''
        if self.path.startswith("/api/v376/overdraw"):
            rng = np.random.default_rng(376)
            n_v = 8192
            pos = rng.normal(0.0, 0.65, size=(n_v, 3)).astype(np.float32)
            idx = rng.integers(0, n_v, size=(n_v * 6,), dtype=np.int32)
            cam = np.array([0.0, 1.35, 3.2], dtype=np.float32)
            self._send_json(200, optimize_overdraw_clusters(pos, idx, cam, 64, 32))
            return
'''
    src = src.replace('if self.path.startswith("/api/v375/meshopt"):', handler + '\n        if self.path.startswith("/api/v375/meshopt"):')
    PY_FILE.write_text(src)

html = HTML_FILE.read_text()
if "runOverdrawV376" not in html:
    lt, gt = chr(60), chr(62)
    btn_inject = (
        f"{lt}button onclick='runOverdrawV376()' style='background:#7c4dff;color:#fff;border:0;"
        f"border-radius:4px;padding:2px 7px;font-weight:bold;cursor:pointer'{gt}Z-SORT{lt}/button{gt}"
    )
    html = html.replace("OPT PASS</button>", "OPT PASS</button>" + btn_inject)
    js_inject = (
        f"{lt}script{gt}\n"
        "async function runOverdrawV376(){\n"
        "  const out = document.getElementById('v375-meshopt-out');\n"
        "  out.textContent = 'Sorting H1/G1 64-tri clusters...';\n"
        "  const r = await fetch('/api/v376/overdraw');\n"
        "  const d = await r.json();\n"
        "  const parts = Array.of(\n"
        "    d.cluster_count + ' clusters',\n"
        "    'Early-Z -' + d.overdraw_reduction_pct + '%',\n"
        "    'ACMR ' + d.acmr_preserved + ' (' + d.elapsed_ms + 'ms)'\n"
        "  );\n"
        "  out.textContent = parts.join(' | ');\n"
        "}\n"
        f"{lt}/script{gt}\n"
    )
    html = html.replace("<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>", js_inject + "</body>")
    HTML_FILE.write_text(html)
print("v376 overdraw patch complete.")