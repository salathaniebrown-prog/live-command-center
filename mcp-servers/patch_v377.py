import pathlib, urllib.parse

BASE = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
PY_FILE = BASE / "hypermesh_8325.py"
HTML_FILE = BASE / "hypermesh_8325.html"

src = PY_FILE.read_text()
if "urllib.parse" not in src:
    src = "import urllib.parse\n" + src

old_cam_line = 'cam = np.array([0.0, 1.35, 3.2], dtype=np.float32)'
new_cam_line = (
    'qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)\n'
    '            cx = float(qs.get("cx", ["0.0"])[0])\n'
    '            cy = float(qs.get("cy", ["1.35"])[0])\n'
    '            cz = float(qs.get("cz", ["3.2"])[0])\n'
    '            cam = np.array([cx, cy, cz], dtype=np.float32)'
)
if old_cam_line in src:
    src = src.replace(old_cam_line, new_cam_line)
    PY_FILE.write_text(src)

html = HTML_FILE.read_text()
if "v377CamGuard" not in html:
    lt, gt = chr(60), chr(62)
    js_v377 = (
        f"{lt}script{gt}\n"
        "const v377CamGuard = {\n"
        "  lastDir: null,\n"
        "  cosThresh: Math.cos(30 * Math.PI / 180),\n"
        "  busy: false,\n"
        "  reindexes: 0\n"
        "};\n"
        "async function v377CheckOrbitDelta(){\n"
        "  const c = window.camera || window._camera || (window.scene && window.scene.userData && window.scene.userData.camera);\n"
        "  if(!c || !c.position || v377CamGuard.busy) return;\n"
        "  const p = c.position;\n"
        "  const len = Math.hypot(p.x, p.y, p.z) || 1;\n"
        "  const dx = p.x / len, dy = p.y / len, dz = p.z / len;\n"
        "  if(!v377CamGuard.lastDir){\n"
        "    v377CamGuard.lastDir = Array.of(dx, dy, dz);\n"
        "    return;\n"
        "  }\n"
        "  const ld = v377CamGuard.lastDir;\n"
        "  const dot = dx * ld.at(0) + dy * ld.at(1) + dz * ld.at(2);\n"
        "  if(dot < v377CamGuard.cosThresh){\n"
        "    v377CamGuard.busy = true;\n"
        "    v377CamGuard.lastDir = Array.of(dx, dy, dz);\n"
        "    const deg = Math.round(Math.acos(Math.max(-1, Math.min(1, dot))) * 180 / Math.PI);\n"
        "    try {\n"
        "      const q = 'cx=' + p.x.toFixed(3) + '&cy=' + p.y.toFixed(3) + '&cz=' + p.z.toFixed(3);\n"
        "      const r = await fetch('/api/v376/overdraw?' + q);\n"
        "      const d = await r.json();\n"
        "      v377CamGuard.reindexes += 1;\n"
        "      const out = document.getElementById('v375-meshopt-out');\n"
        "      if(out){\n"
        "        const msg = Array.of(\n"
        "          'Δ' + deg + '° #' + v377CamGuard.reindexes,\n"
        "          'Early-Z -' + d.overdraw_reduction_pct + '%',\n"
        "          d.elapsed_ms + 'ms'\n"
        "        );\n"
        "        out.textContent = msg.join(' | ');\n"
        "      }\n"
        "    } finally {\n"
        "      v377CamGuard.busy = false;\n"
        "    }\n"
        "  }\n"
        "}\n"
        "setInterval(v377CheckOrbitDelta, 250);\n"
        f"{lt}/script{gt}\n"
    )
    html = html.replace("<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>", js_v377 + "</body>")
    HTML_FILE.write_text(html)
print("v377 30-deg camera re-index patch complete.")