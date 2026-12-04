def render_dock_js(ports):
    items = ",".join('{"n":"' + p["name"].replace('"', '') + '","p":' + str(p["port"]) + ',"on":' + ("true" if p["online"] else "false") + '}' for p in ports)
    return (
        '(function(){if(document.getElementById("astra-port-dock"))return;'
        'var ps=[' + items + '];'
        'var d=document.createElement("div");d.id="astra-port-dock";'
        'd.style.cssText="position:fixed;bottom:8px;right:8px;z-index:999999;background:rgba(5,11,22,.94);border:1px solid #00f0ff;box-shadow:0 0 16px rgba(0,240,255,.35);padding:5px 8px;border-radius:4px;font-family:monospace;font-size:11px;color:#e2eef8;display:flex;flex-wrap:wrap;gap:5px;align-items:center;max-width:95vw";'
        'var lbl=document.createElement("b");lbl.style.color="#00f0ff";lbl.textContent="ASTRA MESH:";d.appendChild(lbl);'
        'var proto=location.protocol==="https:"?"https:":"http:";var host=location.hostname||"127.0.0.1";'
        'ps.forEach(function(x){var a=document.createElement("a");a.href=proto==="https:"?("/p/"+x.p+"/"):("http://"+host+":"+x.p+"/");a.target="_blank";'
        'a.style.cssText="text-decoration:none;padding:2px 6px;border:1px solid "+(x.on?"#00ff9d":"#173b61")+";color:"+(x.on?"#00ff9d":"#728ca6")+";background:#03070f";'
        'a.textContent=":"+x.p+" "+x.n;d.appendChild(a)});'
        'var cl=document.createElement("button");cl.textContent="x";cl.style.cssText="background:transparent;border:1px solid #ff2a85;color:#ff2a85;cursor:pointer;padding:1px 5px;margin-left:4px";'
        'cl.onclick=function(){d.remove()};d.appendChild(cl);document.body.appendChild(d);})();'
    )
