import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v438_webgl_artifacts.js")

js_code = """(function(){
  if(window.__v438WebGLActive) return;
  window.__v438WebGLActive = true;

  var meshes = {};
  var targetFocus = null;

  function ensureMeshes(list){
    if(typeof THREE === "undefined" || !window.scene) return;
    list.forEach(function(a){
      if(!meshes[a.id]){
        var geo = new THREE.OctahedronGeometry(7.5, 1);
        var mat = new THREE.MeshBasicMaterial({ color: 0xf59e0b, wireframe: true });
        var m = new THREE.Mesh(geo, mat);
        m.name = a.id;
        window.scene.add(m);
        meshes[a.id] = m;
      }
      var obj = meshes[a.id];
      obj.position.set(Number(a.x) || 0, Number(a.y) || 0, Number(a.z) || 0);
      var s = 0.85 + (Number(a.w) || 0.5) * 0.75;
      obj.scale.set(s, s, s);
      obj.rotation.y += 0.04 * (Number(a.v) || 1.0);
      obj.rotation.x += 0.02;
    });

    if(targetFocus && meshes[targetFocus] && window.camera){
      var p = meshes[targetFocus].position;
      window.camera.position.lerp(new THREE.Vector3(p.x + 36, p.y + 22, p.z + 36), 0.14);
      window.camera.lookAt(p.x, p.y, p.z);
    }
  }

  function syncAndBind(){
    fetch("http://localhost:8355/v437_artifacts_live.json?t=" + Date.now())
      .then(function(r){ return r.json(); })
      .then(function(d){
        var list = (d && d.artifacts) ? d.artifacts : Array.of();
        ensureMeshes(list);
        var box = document.getElementById("v437-art-rows");
        if(!box || list.length === 0) return;
        var html = "";
        list.forEach(function(a){
          var active = (targetFocus === a.id);
          var bdr = active ? "2px solid #00f0ff" : "2px solid #f59e0b";
          html += "<div data-aid='" + a.id + "' style='background:rgba(15,23,42,0.92);border-left:" + bdr + ";padding:3px 6px;border-radius:3px;cursor:pointer;'>" +
                  "<div style='display:flex;justify-content:space-between;align-items:center;'>" +
                  "<strong style='color:#fcd34d;'>" + a.id + " // " + a.name + "</strong>" +
                  "<span style='color:#00f0ff;font-weight:bold;'>" + (active ? "[LOCKED]" : "[FLY-TO]") + "</span></div>" +
                  "<div style='color:#cbd5e1;font-size:10px;'>" + a.world + " | W:" + a.w + " V:" + a.v + " | #" + a.sig + "</div>" +
                  "</div>";
        });
        box.innerHTML = html;
        var cards = box.querySelectorAll("div[data-aid]");
        cards.forEach(function(el){
          el.onclick = function(){
            var aid = this.getAttribute("data-aid");
            targetFocus = (targetFocus === aid) ? null : aid;
            if(window.ASTRA_SCENE_HOOKS && typeof window.ASTRA_SCENE_HOOKS.flyToNode === "function" && targetFocus){
              window.ASTRA_SCENE_HOOKS.flyToNode(targetFocus);
            }
          };
        });
      }).catch(function(){});
  }

  syncAndBind();
  setInterval(syncAndBind, 2500);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v438_webgl_artifacts.js"' + chr(62) + chr(60) + '/script' + chr(62)
html_path = os.path.join(base, "hypermesh_8325.html")
if os.path.exists(html_path):
    txt = open(html_path, "r", encoding="utf-8").read()
    if "v438_webgl_artifacts.js" not in txt:
        if chr(60) + "/body" + chr(62) in txt:
            txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        else:
            txt += "\n" + tag
        open(html_path, "w", encoding="utf-8").write(txt)
        print("MOUNTED v438 WEBGL ARTIFACTS ON:", html_path)
