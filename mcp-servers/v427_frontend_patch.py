import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.html"
html = p.read_text()

if "v427-mission-bus" not in html:
    lt = chr(60)
    bus_html = (
        f'{lt}div id="v427-mission-bus" style="margin:8px 0;padding:10px;background:#06121e;'
        f'border:1px solid #10b981;border-radius:6px;font-family:Calibri,sans-serif;font-size:12px;">'
        f'{lt}div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px;">'
        f'{lt}span style="color:#34d399;font-weight:bold;">V427 UNIFIED MISSION BUS & SELF-HEALING MESH:{lt}/span>'
        f'{lt}input id="v427-cmd-input" type="text" placeholder="Broadcast directive across all 8 cockpits + SQLite WAL..." '
        f'style="flex:1;min-width:210px;background:#0f172a;color:#f8fafc;border:1px solid #334155;'
        f'padding:5px 8px;border-radius:4px;font-family:Calibri,sans-serif;"/>'
        f'{lt}button onclick="v427RunBus(false,true)" style="background:#059669;color:#fff;border:none;'
        f'padding:5px 12px;border-radius:4px;cursor:pointer;font-weight:bold;font-family:Calibri,sans-serif;">BROADCAST ALL{lt}/button>'
        f'{lt}button onclick="v427RunBus(true,false)" style="background:#d97706;color:#fff;border:none;'
        f'padding:5px 12px;border-radius:4px;cursor:pointer;font-weight:bold;font-family:Calibri,sans-serif;">HEAL OFFLINE PORTS{lt}/button>'
        f'{lt}span id="v427-bus-status" style="color:#a7f3d0;font-weight:bold;">SCANNING MESH...{lt}/span>'
        f'{lt}/div>'
        f'{lt}div id="v427-port-pills" style="display:flex;gap:6px;flex-wrap:wrap;">{lt}/div>'
        f'{lt}/div>'
    )
    js_code = (
        f'{lt}script>'
        'async function v427RunBus(heal,sendCmd){'
        'const st=document.getElementById("v427-bus-status");'
        'const inp=document.getElementById("v427-cmd-input");'
        'const pills=document.getElementById("v427-port-pills");'
        'const dir=(sendCmd&&inp)?inp.value.trim():"";'
        'if(sendCmd&&inp&&dir)inp.value="";'
        'try{'
        'const q="heal="+(heal?"1":"0")+(dir?"&directive="+encodeURIComponent(dir):"");'
        'const r=await fetch("http://localhost:8355/api/v13/mission_bus?"+q);'
        'const d=await r.json();'
        'if(!d.ok)return;'
        'if(st){'
        'const extra=d.directive?(" | SENT: "+d.directive):"";'
        'st.textContent="MESH ONLINE: "+d.online+"/"+d.total+" ("+d.ts+")"+extra;'
        '}'
        'if(pills){'
        'pills.innerHTML="";'
        'const arr=Array.isArray(d.nodes)?d.nodes:Array.of();'
        'arr.forEach(n=>{'
        'const a=document.createElement("a");'
        'a.href="http://localhost:"+n.port+"/";'
        'a.target="_blank";'
        'const bg=n.online?"#064e3b":(n.respawned?"#78350f":"#450a0a");'
        'const bd=n.online?"#10b981":(n.respawned?"#f59e0b":"#ef4444");'
        'a.style.cssText="text-decoration:none;color:#f8fafc;background:"+bg+";border:1px solid "+bd+";padding:3px 8px;border-radius:4px;font-weight:bold;";'
        'a.textContent=":"+n.port+" "+n.label+(n.online?" [UP]":(n.respawned?" [HEALING]":" [DOWN]"));'
        'pills.appendChild(a);'
        '});'
        '}'
        '}catch(e){if(st)st.textContent="BUS SYNCING...";}}'
        'setInterval(()=>v427RunBus(false,false),4000);'
        'window.addEventListener("load",()=>v427RunBus(false,false));'
        f'{lt}/script>'
    )
    anchor = 'id="v426-htop7-bar"'
    if anchor in html:
        start_div = html.find(anchor)
        end_block = html.find(lt + "/div>" + lt + "/div>", start_div)
        if end_block != -1:
            pos = end_block + 12
            html = html[:pos] + bus_html + html[pos:]
        else:
            html = html.replace("</body>", bus_html + "</body>")
    else:
        html = html.replace("</body>", bus_html + "</body>")
    html = html.replace("</body>", js_code + "\n</body>")
    p.write_text(html)
    print("PATCHED_FRONTEND_V427")
else:
    print("ALREADY_PATCHED_FRONTEND_V427")
