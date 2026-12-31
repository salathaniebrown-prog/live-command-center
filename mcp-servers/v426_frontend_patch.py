import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.html"
html = p.read_text()

if "v426-htop7-bar" not in html:
    lt = chr(60)
    bar_html = (
        f'{lt}div id="v426-htop7-bar" style="margin:8px 0;padding:8px 10px;background:#07101e;'
        f'border:1px solid #0ea5e9;border-radius:6px;font-family:Calibri,sans-serif;font-size:12px;">'
        f'{lt}div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
        f'{lt}span style="color:#38bdf8;font-weight:bold;">7-MODEL ONLINE HTOP // libastra_lru_moe.so (1-LAYER PREFETCH){lt}/span>'
        f'{lt}span id="v426-htop7-meta" style="color:#4ade80;font-weight:bold;">548 MB UVM{lt}/span>'
        f'{lt}/div>'
        f'{lt}div id="v426-htop7-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:6px;">'
        f'Loading 7-model slots...{lt}/div>'
        f'{lt}/div>'
    )
    js_code = (
        f'{lt}script>'
        'async function v426PollHtop7(){'
        'try{'
        'const r=await fetch("http://localhost:8355/api/v13/htop7_bridge");'
        'const d=await r.json();'
        'if(!d.ok)return;'
        'const meta=document.getElementById("v426-htop7-meta");'
        'const grid=document.getElementById("v426-htop7-grid");'
        'if(meta)meta.textContent=(d.live?"[LIVE :8325] ":"[C-LRU LOCAL] ")+(d.total_mb||548)+" MB // "+(d.so_loaded?"SO:OK":"SO:SIM");'
        'if(!grid)return;'
        'const list=Array.isArray(d.models)?d.models:Array.of();'
        'grid.innerHTML="";'
        'list.forEach((m,idx)=>{'
        'const card=document.createElement("div");'
        'card.style.cssText="background:#0c192e;border:1px solid #1e3a5f;border-radius:4px;padding:5px 7px;";'
        'const nm=m.name||m.model||("SLOT-"+(idx+1));'
        'const mb=m.ram_mb||m.mb||m.vram||"--";'
        'const hit=m.hit||m.cache||m.acc||"OK";'
        'const st=m.state||m.status||"ACTIVE";'
        'card.innerHTML=String.fromCharCode(60)+"div style=\\"color:#e2e8f0;font-weight:bold;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;\\""+String.fromCharCode(62)+nm+String.fromCharCode(60)+"/div"+String.fromCharCode(62)'
        '+String.fromCharCode(60)+"div style=\\"color:#7dd3fc;font-size:11px;\\""+String.fromCharCode(62)+mb+"MB | "+hit+" | "+st+String.fromCharCode(60)+"/div"+String.fromCharCode(62);'
        'grid.appendChild(card);'
        '});'
        '}catch(e){}}'
        'setInterval(v426PollHtop7,2500);'
        'window.addEventListener("load",v426PollHtop7);'
        f'{lt}/script>'
    )
    anchor = 'id="v425-hm-sync"'
    if anchor in html:
        start_div = html.find(anchor)
        # insert right after the v425-hm-sync closing div block
        end_block = html.find(lt + "/div>" + lt + "/div>", start_div)
        if end_block != -1:
            pos = end_block + 12
            html = html[:pos] + bar_html + html[pos:]
        else:
            html = html.replace("<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
</body>", bar_html + "</body>")
    else:
        html = html.replace("</body>", bar_html + "</body>")
    html = html.replace("</body>", js_code + "\n</body>")
    p.write_text(html)
    print("PATCHED_FRONTEND_V426")
else:
    print("ALREADY_PATCHED_FRONTEND_V426")