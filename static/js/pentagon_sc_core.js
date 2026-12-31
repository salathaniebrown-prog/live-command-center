(function(){
  if (!window.THREE || !window.scene) return;
  const old = window.scene.getObjectByName("PENTAGON_SC_CORE");
  if (old) window.scene.remove(old);
  const root = new THREE.Group();
  root.name = "PENTAGON_SC_CORE";
  root.position.set(0, 1.2, -3.5);
  window.scene.add(root);

  const rings = Array.of(2.2, 3.2, 4.2, 5.2).map((r, i) => {
    const m = new THREE.Mesh(
      new THREE.CylinderGeometry(r, r, 0.25, 5, 1, true),
      new THREE.MeshBasicMaterial({ color: i === 0 ? 0x00f5d4 : 0x1e90ff, wireframe: true, transparent: true, opacity: 0.65 })
    );
    m.position.y = i * 0.12;
    root.add(m);
    return m;
  });

  const core = new THREE.Mesh(
    new THREE.IcosahedronGeometry(1.1, 2),
    new THREE.MeshBasicMaterial({ color: 0x00ff9d, wireframe: true })
  );
  core.position.y = 1.6;
  root.add(core);

  const towers = Array.of();
  const pulses = Array.of();
  for (let i = 0; i < 5; i++) {
    const a = (i * 2 * Math.PI) / 5 - Math.PI / 2;
    const wx = Math.cos(a) * 4.4, wz = Math.sin(a) * 4.4;
    const t = new THREE.Mesh(new THREE.BoxGeometry(0.85, 2.0, 0.85), new THREE.MeshBasicMaterial({ color: 0x00f5d4, wireframe: true }));
    t.position.set(wx, 1.0, wz);
    t.lookAt(0, 1.0, 0);
    t.userData = { idx: i };
    root.add(t);
    towers.push(t);
    const p = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 8), new THREE.MeshBasicMaterial({ color: 0xffd166 }));
    root.add(p);
    pulses.push({ mesh: p, wx: wx, wz: wz, phase: i * 0.2 });
  }

  const cam = window.camera || window.activeCamera;
  const homePos = cam ? cam.position.clone() : new THREE.Vector3(0, 8, 12);
  const homeTgt = (window.controls && window.controls.target) ? window.controls.target.clone() : new THREE.Vector3(0, 1.5, -3.5);
  let fly = false, sel = -1, data = null;
  const dstPos = homePos.clone(), dstTgt = homeTgt.clone();

  let hud = document.getElementById("pentagon-sc-hud");
  if (!hud) {
    hud = document.createElement("div");
    hud.id = "pentagon-sc-hud";
    hud.style.cssText = "position:fixed;bottom:12px;left:12px;z-index:9999;background:rgba(6,12,24,0.92);border:1px solid #00f5d4;color:#e0fbfc;font-family:monospace;font-size:11px;padding:10px;border-radius:6px;max-width:340px;";
    document.body.appendChild(hud);
  }

  function resetView(){
    sel = -1;
    towers.forEach((t) => t.scale.setScalar(1.0));
    dstPos.copy(homePos);
    dstTgt.copy(homeTgt);
    fly = true;
    drawHud();
  }

  function focusWing(i){
    const t = towers.at(i);
    if (!t) return;
    sel = i;
    towers.forEach((m, k) => m.scale.setScalar(k === i ? 1.3 : 1.0));
    const wp = new THREE.Vector3();
    t.getWorldPosition(wp);
    const rad = new THREE.Vector3(t.position.x, 0, t.position.z).normalize();
    dstTgt.copy(wp);
    dstPos.copy(wp).addScaledVector(rad, 3.6).add(new THREE.Vector3(0, 2.2, 0));
    fly = true;
    drawHud();
  }

  function drawHud(){
    if (!data) return;
    const h = data.host || {};
    const wings = Array.of(...(data.wings || Array.of()));
    let sub = "<span style='color:#8ecae6'>Tap Wing Tower for camera fly-to & PID/log</span>";
    if (sel >= 0 && wings.at(sel)) {
      const w = wings.at(sel);
      sub = "<div style='margin-top:5px;border-top:1px dashed #00f5d4;padding-top:5px'>" +
        "<b style='color:" + w.color + "'>" + w.name + " (:" + w.port + ")</b> " +
        "<button id='p-rst' style='float:right;background:#00f5d4;color:#000;border:0;padding:1px 5px;font-weight:bold'>RESET</button><br/>" +
        "STATE: " + (w.online ? "LISTENING" : "CLOSED") + " | " + w.pid + "<br/>" +
        "LOG: <span style='color:#ffd166'>" + w.log + "</span></div>";
    }
    hud.innerHTML = "<b style='color:#00f5d4'>[REAL TELEMETRY: TERMUX HOST]</b><br/>" +
      "LOAD: " + h.load_1m + " / " + h.load_5m + " | RAM: " + h.mem_used_mb + "/" + h.mem_total_mb + " MB<br/>CORES (MHz): " + (h.cpu_mhz || Array.of()).join(" / ") + "<br/>" + sub;
    const b = document.getElementById("p-rst");
    if (b) b.onclick = (e) => { e.stopPropagation(); resetView(); };
  }

  const ray = new THREE.Raycaster(), ptr = new THREE.Vector2();
  window.addEventListener("pointerdown", (ev) => {
    if (ev.target && ev.target.id === "p-rst") return;
    const c = window.camera || window.activeCamera;
    if (!c) return;
    ptr.x = (ev.clientX / window.innerWidth) * 2 - 1;
    ptr.y = -(ev.clientY / window.innerHeight) * 2 + 1;
    ray.setFromCamera(ptr, c);
    const hit = ray.intersectObjects(towers, false);
    if (hit.length > 0) focusWing(hit.at(0).object.userData.idx);
  });

  async function poll(){
    try {
      const r = await fetch("/api/pentagon_telemetry");
      data = await r.json();
      Array.of(...(data.wings || Array.of())).forEach((w, i) => {
        if (towers.at(i)) towers.at(i).material.color.set(w.color);
      });
      drawHud();
    } catch (e) {}
  }

  let tick = 0;
  function loop(){
    requestAnimationFrame(loop);
    tick += 0.025;
    core.rotation.y += 0.015;
    rings.forEach((r, i) => { r.rotation.y += (i % 2 === 0 ? 0.004 : -0.004); });
    pulses.forEach((p) => {
      const t = (tick + p.phase) % 1.0;
      p.mesh.position.set(p.wx * (1 - t), 1.1 + Math.sin(t * Math.PI) * 0.5, p.wz * (1 - t));
    });
    const c = window.camera || window.activeCamera;
    if (fly && c) {
      c.position.lerp(dstPos, 0.08);
      if (window.controls && window.controls.target) {
        window.controls.target.lerp(dstTgt, 0.1);
        window.controls.update();
      } else {
        c.lookAt(dstTgt);
      }
      if (c.position.distanceTo(dstPos) < 0.05) fly = false;
    }
  }
  setInterval(poll, 2500);
  poll();
  loop();
})();

(function initCockpitPromptBar(){
  if (document.getElementById("pentagon-nl-bar")) return;
  const bar = document.createElement("div");
  bar.id = "pentagon-nl-bar";
  bar.style.cssText = "position:fixed;bottom:12px;right:12px;z-index:9999;background:rgba(6,12,24,0.94);border:1px solid #00f5d4;color:#e0fbfc;font-family:monospace;font-size:11px;padding:8px 10px;border-radius:6px;width:330px;max-width:90vw;";
  bar.innerHTML =
    "<div style='color:#00f5d4;font-weight:bold;margin-bottom:5px'>[AI COMMAND BAR -> :8085 GGUF]</div>" +
    "<div style='display:flex;gap:5px'>" +
    "<input id='nl-hud-in' type='text' placeholder='Type regular sentence...' style='flex:1;background:#0b162c;color:#fff;border:1px solid #1e90ff;padding:5px;border-radius:4px;font-family:monospace;font-size:11px'/>" +
    "<button id='nl-hud-go' style='background:#00f5d4;color:#060c18;border:0;border-radius:4px;padding:5px 10px;font-weight:bold;cursor:pointer'>RUN</button>" +
    "</div>" +
    "<pre id='nl-hud-out' style='margin:6px 0 0 0;max-height:110px;overflow:auto;white-space:pre-wrap;color:#ffd166;font-size:10px'></pre>";
  document.body.appendChild(bar);

  const inp = document.getElementById("nl-hud-in");
  const out = document.getElementById("nl-hud-out");
  async function sendPrompt(){
    const q = inp.value.trim();
    if (!q) return;
    out.textContent = "Thinking on :8085...";
    try {
      const r = await fetch("/api/nl_exec", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q })
      });
      const d = await r.json();
      out.textContent = d.cmd ? ("$ " + d.cmd + "\n" + (d.output || d.error || "")) : (d.error || "Error");
    } catch (e) {
      out.textContent = "Fetch error: " + e;
    }
  }
  document.getElementById("nl-hud-go").onclick = sendPrompt;
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") sendPrompt(); });
})();
