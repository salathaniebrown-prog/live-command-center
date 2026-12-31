import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.html"
html = p.read_text()

if "v425-hm-sync" not in html:
    lt = chr(60)
    grid_html = (
        f'{lt}div id="v425-hm-sync" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));'
        f'gap:8px;margin:8px 0;font-family:Calibri,sans-serif;font-size:12px;">'
        f'{lt}div style="background:#081221;border:1px solid #1d4ed8;border-radius:6px;padding:8px;">'
        f'{lt}div style="color:#60a5fa;font-weight:bold;margin-bottom:4px;">AECI INDEX // 30-NODE CLUSTER{lt}/div>'
        f'{lt}div id="v425-aeci-body" style="color:#cbd5e1;line-height:1.35;">Syncing :8325 AECI...{lt}/div>'
        f'{lt}/div>'
        f'{lt}div style="background:#081221;border:1px solid #0d9488;border-radius:6px;padding:8px;">'
        f'{lt}div style="color:#2dd4bf;font-weight:bold;margin-bottom:4px;">TRI-NAV SPINE // VCF GUIDANCE{lt}/div>'
        f'{lt}div id="v425-trinav-body" style="color:#cbd5e1;line-height:1.35;">Syncing :8325 Tri-Nav...{lt}/div>'
        f'{lt}/div>'
        f'{lt}div style="background:#081221;border:1px solid #7c3aed;border-radius:6px;padding:8px;">'
        f'{lt}div style="color:#c084fc;font-weight:bold;margin-bottom:4px;">PERPLEXITY SONAR // CITATIONS{lt}/div>'
        f'{lt}div id="v425-sonar-body" style="color:#cbd5e1;line-height:1.35;">Syncing :8325 Sonar...{lt}/div>'
        f'{lt}/div>'
        f'{lt}/div>'
    )
    js_code = (
        f'{lt}script>'
        'async function v425Sync8325(){'
        'try{'
        'const r=await fetch("http://localhost:8355/api/v13/hypermesh_bridge");'
        'const d=await r.json();'
        'if(!d.ok)return;'
        'const tag=d.live_8325?"[LIVE :8325]":"[WAL SYNC]";'
        'const a=document.getElementById("v425-aeci-body");'
        'const t=document.getElementById("v425-trinav-body");'
        'const s=document.getElementById("v425-sonar-body");'
        'if(a)a.textContent=tag+" AECI: "+d.aeci.index+" // "+d.aeci.mode+" | WGT: "+d.aeci.weights+" | "+d.aeci.cluster;'
        'if(t)t.textContent=tag+" "+d.trinav.stealth+" | TCP: "+d.trinav.tcp+" | VCF: "+d.trinav.vcf+" | "+d.trinav.haptic;'
        'if(s)s.textContent=tag+" "+d.sonar.status+" | "+d.sonar.prefetch+" | SRC: "+d.sonar.ref;'
        '}catch(e){}}'
        'setInterval(v425Sync8325,3000);'
        'window.addEventListener("load",v425Sync8325);'
        f'{lt}/script>'
    )
    anchor = 'id="v422-log-box"'
    if anchor in html:
        end_pre = html.find(lt + "/pre>", html.find(anchor))
        if end_pre != -1:
            pos = end_pre + 6
            html = html[:pos] + grid_html + html[pos:]
        else:
            html = html.replace("<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>", grid_html + "</body>")
    else:
        html = html.replace("</body>", grid_html + "</body>")
    html = html.replace("</body>", js_code + "\n</body>")
    p.write_text(html)
    print("PATCHED_FRONTEND_V425")
else:
    print("ALREADY_PATCHED_FRONTEND_V425")