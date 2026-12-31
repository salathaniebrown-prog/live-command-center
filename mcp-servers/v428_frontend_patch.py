import pathlib

base = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers"
lt = chr(60)

def build_snippet(port):
    banner = (
        f'{lt}div id="v428-bus-banner" style="position:fixed;top:6px;left:50%;transform:translateX(-50%);'
        f'z-index:99999;background:#042f2e;border:1px solid #10b981;color:#ecfdf5;padding:4px 14px;'
        f'border-radius:6px;font-family:Calibri,sans-serif;font-size:12px;font-weight:bold;'
        f'box-shadow:0 0 12px rgba(16,185,129,0.45);max-width:92vw;white-space:nowrap;'
        f'overflow:hidden;text-overflow:ellipsis;cursor:pointer;" '
        f'onclick="window.open(\'http://localhost:8355/\',\'_blank\')">'
        f'MISSION BUS [:{port}] // SYNCING WAL...{lt}/div>'
    )
    script = (
        f'{lt}script>'
        'let v428LastId=0;'
        'async function v428PollBus(){'
        'try{'
        f'const r=await fetch("http://localhost:{port}/api/v428/latest_directive");'
        'const d=await r.json();'
        'const b=document.getElementById("v428-bus-banner");'
        'if(!d.ok||!b)return;'
        f'b.textContent="MISSION BUS [#{port} | "+d.ts+" | "+d.online_count+"/8 UP]: "+d.directive;'
        'if(d.id&&d.id!==v428LastId){'
        'v428LastId=d.id;'
        'b.style.background="#065f46";'
        'b.style.borderColor="#34d399";'
        'setTimeout(()=>{b.style.background="#042f2e";b.style.borderColor="#10b981";},2200);'
        '}'
        '}catch(e){}}'
        'setInterval(v428PollBus,2500);'
        'window.addEventListener("load",v428PollBus);'
        f'{lt}/script>'
    )
    return banner + "\n" + script

targets = Array.of(("hypermesh_8325.html", "8325"), ("astra_master_8350.html", "8350")) if False else [
    ("hypermesh_8325.html", "8325"),
    ("astra_master_8350.html", "8350"),
]

for fname, port in targets:
    fp = base / fname
    if not fp.exists():
        print(f"SKIP_MISSING_{fname}")
        continue
    html = fp.read_text()
    if "v428-bus-banner" in html:
        print(f"ALREADY_PATCHED_{fname}")
        continue
    snip = build_snippet(port)
    if "<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>" in html:
        html = html.replace("</body>", snip + "\n</body>", 1)
    else:
        html = html + "\n" + snip
    fp.write_text(html)
    print(f"PATCHED_V428_FRONTEND_{fname}")