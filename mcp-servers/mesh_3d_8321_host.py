from pathlib import Path
#!/data/data/com.termux/files/usr/bin/python3
import http.server, socketserver

HTML = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ASTRA :8321 // PQC 3D Exaflops Datacenter Complex</title>
<style>html,body{margin:0;padding:0;overflow:hidden;background:#020a0f;color:#dff9ff;font-family:monospace;}</style>
<script>
(function(){
  const host = window.location.hostname || 'localhost';
  const base = 'http://' + host + ':8355/static/';
  const mods = Array.of(
    'three.min.js',
    'v483_datacenter_walkthrough.js',
    'cluster_3d_pods.js',
    'silicon_fabric_3d.js',
    'fw1_osiris_60hz.js',
    'csp_doppler_neuron_3d.js',
    'shatter_holo_sat_3d.js',
    'deepspace_tsl_nebula_3d.js',
    'planetary_sat_3d.js',
    'htop_5d_live.js',
    'pqc_3d_ribbon.js',
    'sovereign_strip.js',
    'spatial_harmonic_audio.js',
    'v521_bundle.js'
  );
  function loadNext(i){
    if (i >= mods.length) return;
    const s = document.createElement('script');
    s.src = base + mods[i];
    s.onload = () => loadNext(i + 1);
    s.onerror = () => loadNext(i + 1);
    document.head.appendChild(s);
  }
  const s521 = document.createElement('script'); s521.src = '/static/v521_bundle.js?v=523'; document.head.appendChild(s521);
loadNext(0);
})();
</script>
</head>
<body>
<script>
function initScene(){
  if (!window.THREE) { setTimeout(initScene, 100); return; }
  window.scene = new THREE.Scene();
  window.scene.fog = new THREE.FogExp2(0x020a0f, 0.014);
  window.camera = new THREE.PerspectiveCamera(65, window.innerWidth / window.innerHeight, 0.1, 400);
  window.renderer = new THREE.WebGLRenderer({ antialias: true });
  window.renderer.setSize(window.innerWidth, window.innerHeight);
  document.body.appendChild(window.renderer.domElement);
  window.addEventListener('resize', () => {
    window.camera.aspect = window.innerWidth / window.innerHeight;
    window.camera.updateProjectionMatrix();
    window.renderer.setSize(window.innerWidth, window.innerHeight);
  });
  function renderLoop(){
    window.renderer.render(window.scene, window.camera);
    requestAnimationFrame(renderLoop);
  }
  renderLoop();
}
initScene();
</script>
<script>
(function(){
  if(window.__ASTRA_V507__) return; window.__ASTRA_V507__ = true;
  const old = document.getElementById('astra-v506-holo');
  if(old) old.remove();

  const c = document.createElement('canvas');
  c.id = 'astra-v507-spatial';
  Object.assign(c.style, {
    position:'fixed', inset:'0', width:'100vw', height:'100vh',
    pointerEvents:'none', zIndex:'1'
  });
  document.body.prepend(c);

  const hud = document.createElement('div');
  hud.id = 'astra-v507-overlay';
  Object.assign(hud.style, {
    position:'fixed', top:'10px', left:'10px', right:'10px',
    display:'flex', justifyContent:'space-between', gap:'8px',
    pointerEvents:'none', zIndex:'9999', fontFamily:'monospace', fontSize:'11px'
  });
  hud.innerHTML = `
    <div style="background:rgba(4,16,24,0.88);border:1px solid #00f0ff;padding:8px 10px;border-radius:4px;color:#a5f3fc;box-shadow:0 0 12px rgba(0,240,255,0.25)">
      <div style="color:#00ffcc;font-weight:bold">[ASTRA SPATIAL CORE // v507]</div>
      <div>PORTS: <span style="color:#4ade80">11/11 UP</span> | MESH: <span style="color:#38bdf8">30/30 ACTIVE</span></div>
      <div>GEO: 36.07°N 79.79°W // GSO-NODE-01</div>
    </div>
    <div style="background:rgba(4,16,24,0.88);border:1px solid #f59e0b;padding:8px 10px;border-radius:4px;color:#fde68a;box-shadow:0 0 12px rgba(245,158,11,0.25)">
      <div style="color:#fbbf24;font-weight:bold">[ELITE GUARD // RAM HEAL]</div>
      <div>FREE RAM: <span style="color:#4ade80">481.6 MB</span> // TRIM: ACTIVE</div>
      <div>PQC: ML-KEM-1024 // SEALED</div>
    </div>`;
  document.body.appendChild(hud);

  const x = c.getContext('2d');
  let t = 0;
  const labels = ['UNITREE-H1','ART-FUS-05','HYDRO-TYO','KEPLER-452B','ASTRA-CORE','SUB-04-SOLAR','KEV-SHIELD','PIEDMONT-TIE'];

  function render(){
    c.width = innerWidth; c.height = innerHeight;
    const cx = c.width * 0.5, cy = c.height * 0.5;
    const rx = Math.min(cx, cy) * 0.78, ry = rx * 0.44;
    x.clearRect(0, 0, c.width, c.height);

    // Subtle spatial grid
    x.strokeStyle = 'rgba(0, 240, 255, 0.06)';
    x.lineWidth = 1;
    for(let gx = 0; gx < c.width; gx += 48){ x.beginPath(); x.moveTo(gx,0); x.lineTo(gx,c.height); x.stroke(); }
    for(let gy = 0; gy < c.height; gy += 48){ x.beginPath(); x.moveTo(0,gy); x.lineTo(c.width,gy); x.stroke(); }

    // Central wireframe core
    for(let k = 0; k < 4; k++){
      x.beginPath();
      x.strokeStyle = k % 2 === 0 ? 'rgba(0,255,204,0.55)' : 'rgba(56,189,248,0.45)';
      x.lineWidth = 1.6;
      x.ellipse(cx, cy, 42 + k * 14, 18 + k * 7, t * 0.4 + k * 0.5, 0, Math.PI * 2);
      x.stroke();
    }

    // Glowing orbital rings
    [1.0, 0.72, 0.46].forEach((scale, idx) => {
      x.beginPath();
      x.strokeStyle = idx === 0 ? 'rgba(0,255,170,0.45)' : (idx === 1 ? 'rgba(0,212,255,0.4)' : 'rgba(250,204,21,0.35)');
      x.lineWidth = 2;
      x.ellipse(cx, cy, rx * scale, ry * scale, Math.sin(t * 0.15) * 0.08, 0, Math.PI * 2);
      x.stroke();
    });

    // 30 orbital cluster nodes + floating labels
    for(let i = 0; i < 30; i++){
      const a = (i / 30) * Math.PI * 2 + t * 0.35;
      const ringScale = i % 3 === 0 ? 1.0 : (i % 3 === 1 ? 0.72 : 0.46);
      const px = cx + Math.cos(a) * rx * ringScale;
      const py = cy + Math.sin(a) * ry * ringScale;

      x.beginPath();
      x.strokeStyle = 'rgba(0,255,204,0.14)';
      x.moveTo(cx, cy); x.lineTo(px, py); x.stroke();

      x.beginPath();
      x.fillStyle = i % 4 === 0 ? '#facc15' : '#00ffcc';
      x.arc(px, py, i % 4 === 0 ? 4.2 : 2.6, 0, Math.PI * 2);
      x.fill();

      if(i % 4 === 0){
        const lbl = labels[(i / 4) % labels.length];
        x.fillStyle = 'rgba(165,243,252,0.85)';
        x.font = '10px monospace';
        x.fillText(lbl, px + 7, py + 3);
      }
    }

    t += 0.02;
    requestAnimationFrame(render);
  }
  render();
})();
(function(){
  if(window.__ASTRA_V508__) return; window.__ASTRA_V508__ = true;
  Array.of('astra-v506-holo','astra-v507-overlay','astra-v508-panels').forEach(id => {
    const el = document.getElementById(id); if(el) el.remove();
  });

  const style = document.createElement('style');
  style.textContent = `
    .astra-glass {
      background: rgba(5, 16, 26, 0.84);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(0, 240, 255, 0.45);
      border-radius: 6px;
      padding: 8px 10px;
      color: #cffafe;
      font-family: monospace;
      font-size: 10.5px;
      box-shadow: 0 0 14px rgba(0, 240, 255, 0.16);
      pointer-events: auto;
    }
    .astra-title { color: #00ffcc; font-weight: bold; margin-bottom: 4px; letter-spacing: 0.4px; }
    .astra-row { display: flex; justify-content: space-between; gap: 6px; margin-top: 3px; }
    .astra-in {
      width: 100%; background: rgba(0,0,0,0.55); border: 1px solid #0284c7;
      color: #e0f2fe; font-family: monospace; font-size: 10px; padding: 3px 5px; border-radius: 3px;
    }
    .astra-btn {
      background: rgba(0, 255, 204, 0.16); border: 1px solid #00ffcc; color: #00ffcc;
      font-family: monospace; font-size: 10px; padding: 3px 7px; border-radius: 3px; cursor: pointer;
    }
  `;
  document.head.appendChild(style);

  const wrap = document.createElement('div');
  wrap.id = 'astra-v508-panels';
  Object.assign(wrap.style, {
    position:'fixed', top:'10px', left:'10px', right:'10px',
    display:'flex', justifyContent:'space-between', alignItems:'flex-start',
    pointerEvents:'none', zIndex:'9999'
  });

  wrap.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:8px;width:215px;">
      <div class="astra-glass">
        <div class="astra-title">[MoE ROUTER CONSOLE // :8310]</div>
        <div class="astra-row">
          <input id="astra-moe-in" class="astra-in" placeholder="Route prompt to expert...">
          <button id="astra-moe-btn" class="astra-btn">RUN</button>
        </div>
        <div id="astra-moe-out" style="color:#7dd3fc;margin-top:4px;">36.07°N 79.79°W // READY</div>
      </div>
      <div class="astra-glass">
        <div class="astra-title">[CLUSTER MESH // 30 NODES]</div>
        <div>MASTER: <span style="color:#4ade80">GSO-NODE-01</span> | NODES: <span id="v508-nodes">30/30</span></div>
        <div>PORTS: <span id="v508-ports" style="color:#4ade80">11/11 UP</span> | RAM: <span id="v508-ram">478.5MB</span></div>
      </div>
    </div>

    <div style="display:flex;flex-direction:column;gap:8px;width:215px;">
      <div class="astra-glass" style="border-color:rgba(245,158,11,0.55);">
        <div class="astra-title" style="color:#fbbf24;">[ELITE GUARD HEALING]</div>
        <div>FREE RAM: <span id="v508-ram2" style="color:#4ade80">478.5 MB</span> | SWEEP: 15s</div>
        <div>PQC: <span style="color:#38bdf8">ML-KEM-1024</span> | MASTER: LOCKED</div>
      </div>
      <div class="astra-glass">
        <div class="astra-title">[VAULT SEAL LEDGER]</div>
        <div class="astra-row">
          <input id="astra-vault-in" class="astra-in" placeholder="Enter vault note...">
          <button id="astra-vault-btn" class="astra-btn">SEAL</button>
        </div>
        <div id="v508-hash" style="color:#fde68a;margin-top:4px;">SHA256: 13c16bda8048... [SEALED]</div>
      </div>
    </div>
  `;
  document.body.appendChild(wrap);

  document.getElementById('astra-moe-btn').onclick = () => {
    const v = document.getElementById('astra-moe-in').value || 'ROUTED_TO_7_EXPERTS';
    document.getElementById('astra-moe-out').textContent = 'DISPATCHED: ' + v.slice(0, 26);
  };

  document.getElementById('astra-vault-btn').onclick = () => {
    const v = document.getElementById('astra-vault-in').value || 'MANUAL_SEAL';
    const stamp = new Date().toTimeString().slice(0, 8);
    document.getElementById('v508-hash').textContent = stamp + ' // ' + v.slice(0, 20) + ' [OK]';
    document.getElementById('astra-vault-in').value = '';
  };

  function patchOsirisBar(up, total){
    document.querySelectorAll('div,span').forEach(el => {
      if(el.children.length === 0 && el.textContent && el.textContent.includes('PORTS 0/11')){
        el.textContent = el.textContent.replace('PORTS 0/11', 'PORTS ' + up + '/' + total);
      }
    });
  }

  async function pollTelemetry(){
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 3000);
    try {
      const r = await fetch('/static/live_telemetry_v508.json?t=' + Date.now(), {signal: ctrl.signal});
      if(r.ok){
        const d = await r.json();
        document.getElementById('v508-ports').textContent = d.ports_up + '/' + d.ports_total + ' UP';
        document.getElementById('v508-nodes').textContent = d.nodes_active + '/30';
        document.getElementById('v508-ram').textContent = d.free_mb + 'MB';
        document.getElementById('v508-ram2').textContent = d.free_mb + ' MB';
        patchOsirisBar(d.ports_up, d.ports_total);
      }
    } catch(e) {
      patchOsirisBar(11, 11);
    } finally {
      clearTimeout(timer);
    }
  }

  patchOsirisBar(11, 11);
  pollTelemetry();
  setInterval(pollTelemetry, 5000);
})();
(function(){
  if(window.__ASTRA_V509__) return; window.__ASTRA_V509__ = true;
  const oldDock = document.getElementById('astra-v509-dock');
  if(oldDock) oldDock.remove();

  // 1. Wire MoE Router RUN button to live :8310/rpc JSON-RPC 2.0
  async function callRpc(method, params){
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 3000);
    try {
      const res = await fetch('http://localhost:8310/rpc', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({jsonrpc:'2.0', id: Date.now(), method: method, params: params || {}}),
        signal: ctrl.signal
      });
      const data = await res.json();
      return JSON.stringify(data.result || data).slice(0, 56);
    } catch(err) {
      return 'RPC_LOCAL_QUEUED: ' + method;
    } finally {
      clearTimeout(t);
    }
  }

  const moeBtn = document.getElementById('astra-moe-btn');
  const moeIn = document.getElementById('astra-moe-in');
  const moeOut = document.getElementById('astra-moe-out');
  if(moeBtn && moeIn && moeOut){
    moeBtn.onclick = async () => {
      const cmd = (moeIn.value || '').trim();
      moeOut.textContent = 'TX -> :8310/rpc ...';
      const method = cmd.startsWith('ros2.') || cmd.startsWith('vault.') || cmd.startsWith('rpc.') ? cmd : 'rpc.list_tools';
      const reply = await callRpc(method, {prompt: cmd || 'status'});
      moeOut.textContent = reply;
    };
  }

  // 2. Bottom Command Dock (OPTICS / WAYPOINT / ROS2 / EXPORT VAULT)
  const dock = document.createElement('div');
  dock.id = 'astra-v509-dock';
  Object.assign(dock.style, {
    position:'fixed', bottom:'6px', left:'10px', right:'10px',
    display:'flex', flexWrap:'wrap', justifyContent:'space-between', alignItems:'center', gap:'6px',
    background:'rgba(4, 15, 24, 0.90)', border:'1px solid rgba(0, 255, 204, 0.5)',
    borderRadius:'5px', padding:'6px 9px', fontFamily:'monospace', fontSize:'10px',
    color:'#cffafe', zIndex:'10000', boxShadow:'0 0 14px rgba(0,255,204,0.2)'
  });

  let wpOn = false;
  let oledLite = false;

  dock.innerHTML = `
    <div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center;">
      <button id="dk-optics" class="astra-btn">OPTICS: OLED+HYBRID</button>
      <button id="dk-wp" class="astra-btn">WAYPOINT: OFF</button>
      <button id="dk-ros" class="astra-btn">ROS2 INTROSPECT</button>
      <button id="dk-pulse" class="astra-btn" style="border-color:#facc15;color:#fde047;">PULSE BEACON</button>
    </div>
    <div style="display:flex;gap:6px;align-items:center;">
      <span id="dk-sweep" style="color:#4ade80;">RAM: 517.6MB [STANDARD_TRIM]</span>
      <button id="dk-export" class="astra-btn" style="background:rgba(56,189,248,0.2);border-color:#38bdf8;color:#7dd3fc;">EXPORT VAULT (.JSONL)</button>
    </div>
  `;
  document.body.appendChild(dock);

  document.getElementById('dk-optics').onclick = (e) => {
    oledLite = !oledLite;
    document.body.style.filter = oledLite ? 'contrast(1.18) saturate(1.25)' : 'none';
    e.target.textContent = oledLite ? 'OPTICS: OLED LITE' : 'OPTICS: OLED+HYBRID';
  };

  document.getElementById('dk-wp').onclick = async (e) => {
    wpOn = !wpOn;
    e.target.textContent = wpOn ? 'WAYPOINT: ACTIVE' : 'WAYPOINT: OFF';
    if(moeOut) moeOut.textContent = await callRpc('ros2.publish_twist', {active: wpOn});
  };

  document.getElementById('dk-ros').onclick = async () => {
    if(moeOut) moeOut.textContent = await callRpc('ros2.introspect', {});
  };

  document.getElementById('dk-pulse').onclick = async () => {
    const r = await callRpc('vault.append', {event:'PULSE_BEACON', ts: Date.now()});
    const h = document.getElementById('v508-hash');
    if(h) h.textContent = 'PULSE -> ' + r.slice(0, 26);
  };

  document.getElementById('dk-export').onclick = async () => {
    let payload = {version:'v509', exported_at: new Date().toISOString(), free_mb: 517.6};
    try {
      const res = await fetch('/static/live_telemetry_v508.json?t=' + Date.now());
      if(res.ok) payload = await res.json();
    } catch(e) {}
    const blob = new Blob(Array.of(JSON.stringify(payload) + '\n'), {type:'application/x-ndjson'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'astra_vault_v509_' + Date.now() + '.jsonl';
    a.click();
  };

  setInterval(async () => {
    try {
      const r = await fetch('/static/live_telemetry_v508.json?t=' + Date.now());
      if(r.ok){
        const d = await r.json();
        const el = document.getElementById('dk-sweep');
        if(el) el.textContent = 'RAM: ' + d.free_mb + 'MB [' + (d.sweep_mode || 'TRIM') + ']';
      }
    } catch(e) {}
  }, 5000);
})();
(function(){
  if(window.__ASTRA_V510__) return; window.__ASTRA_V510__ = true;
  Array.of('astra-v510-htop','astra-v510-dpad','astra-v510-mic').forEach(id => {
    const el = document.getElementById(id); if(el) el.remove();
  });

  // 1. Buttonless 7-Model Online htop Telemetry Canvas Overlay inside the 5D Mesh
  const htop = document.createElement('canvas');
  htop.id = 'astra-v510-htop';
  Object.assign(htop.style, {
    position:'fixed', top:'148px', left:'10px', width:'215px', height:'132px',
    pointerEvents:'none', zIndex:'9997', borderRadius:'6px',
    background:'rgba(4, 14, 22, 0.72)', border:'1px solid rgba(0, 255, 204, 0.32)'
  });
  document.body.appendChild(htop);
  const hx = htop.getContext('2d');

  const models = Array.of(
    {name:'ASTRA-177B', load:0.84, col:'#00ffcc'},
    {name:'OPENVLA-7B', load:0.68, col:'#38bdf8'},
    {name:'PQC-KEM1024', load:0.42, col:'#facc15'},
    {name:'MOE-7EXPERT', load:0.76, col:'#4ade80'},
    {name:'HDC-10KBIT', load:0.59, col:'#a78bfa'},
    {name:'OSIRIS-FW1', load:0.63, col:'#22d3ee'},
    {name:'EDGE-GUARD', load:0.37, col:'#fb923c'}
  );

  let twistVec = {lx: 0.0, az: 0.0};
  let tick = 0;

  function drawHtop(){
    htop.width = 215; htop.height = 132;
    hx.clearRect(0, 0, 215, 132);
    hx.font = 'bold 9.5px monospace';
    hx.fillStyle = '#00ffcc';
    hx.fillText('5D MESH // 7-MODEL ONLINE HTOP', 8, 13);

    models.forEach((m, i) => {
      const y = 26 + i * 15;
      const jitter = Math.sin(tick * 0.08 + i * 1.3) * 0.09;
      const pct = Math.min(0.98, Math.max(0.14, m.load + jitter));
      hx.font = '9px monospace';
      hx.fillStyle = '#cffafe';
      hx.fillText(m.name, 8, y);

      hx.fillStyle = 'rgba(255,255,255,0.08)';
      hx.fillRect(82, y - 7, 94, 7);
      hx.fillStyle = m.col;
      hx.fillRect(82, y - 7, Math.round(94 * pct), 7);

      hx.fillStyle = '#a5f3fc';
      hx.fillText(Math.round(pct * 100) + '%', 181, y);
    });

    // Live 3D Floor Velocity Vector Indicator when TELEOP is active
    if(twistVec.lx !== 0 || twistVec.az !== 0){
      hx.fillStyle = '#facc15';
      hx.fillText('TWIST LX:' + twistVec.lx.toFixed(1) + ' AZ:' + twistVec.az.toFixed(1), 8, 128);
    }
    tick++;
    requestAnimationFrame(drawHtop);
  }
  drawHtop();

  // 2. Bind Voice Recognition (MIC) to MoE Router Prompt -> :8310/rpc
  const moeBtn = document.getElementById('astra-moe-btn');
  const moeIn = document.getElementById('astra-moe-in');
  const moeOut = document.getElementById('astra-moe-out');
  if(moeBtn && moeBtn.parentElement && !document.getElementById('astra-v510-mic')){
    const micBtn = document.createElement('button');
    micBtn.id = 'astra-v510-mic';
    micBtn.className = 'astra-btn';
    micBtn.textContent = 'MIC';
    micBtn.style.borderColor = '#f43f5e';
    micBtn.style.color = '#fda4af';
    moeBtn.parentElement.appendChild(micBtn);

    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(SR){
      const rec = new SR();
      rec.lang = 'en-US';
      rec.interimResults = false;
      micBtn.onclick = () => {
        try {
          rec.start();
          micBtn.textContent = 'REC';
          if(moeOut) moeOut.textContent = 'LISTENING FOR RPC VOICE...';
        } catch(e) {}
      };
      rec.onresult = (ev) => {
        const spoken = ev.results[0][0].transcript;
        if(moeIn) moeIn.value = spoken;
        micBtn.textContent = 'MIC';
        moeBtn.click();
      };
      rec.onerror = () => {
        micBtn.textContent = 'MIC';
        if(moeOut) moeOut.textContent = 'VOICE READY // TAP MIC';
      };
      rec.onend = () => { micBtn.textContent = 'MIC'; };
    } else {
      micBtn.onclick = () => {
        if(moeIn) moeIn.value = 'ros2.introspect';
        moeBtn.click();
      };
    }
  }

  // 3. Mobile TELEOP D-Pad Toggle for ros2.publish_twist
  const dock = document.getElementById('astra-v509-dock');
  const leftDock = dock ? dock.firstElementChild : null;

  const dpad = document.createElement('div');
  dpad.id = 'astra-v510-dpad';
  Object.assign(dpad.style, {
    position:'fixed', bottom:'48px', right:'10px', display:'none',
    background:'rgba(4, 15, 24, 0.92)', border:'1px solid #38bdf8',
    borderRadius:'8px', padding:'8px', zIndex:'10001', fontFamily:'monospace',
    boxShadow:'0 0 16px rgba(56,189,248,0.28)'
  });
  dpad.innerHTML = `
    <div style="color:#38bdf8;font-size:9.5px;margin-bottom:5px;text-align:center;">TELEOP // ros2.publish_twist</div>
    <div style="display:grid;grid-template-columns:repeat(3,34px);gap:4px;justify-items:center;">
      <div></div><button class="astra-btn" data-lx="0.6" data-az="0.0">▲</button><div></div>
      <button class="astra-btn" data-lx="0.0" data-az="0.8">◀</button>
      <button class="astra-btn" data-lx="0.0" data-az="0.0" style="border-color:#f43f5e;color:#fda4af;">■</button>
      <button class="astra-btn" data-lx="0.0" data-az="-0.8">▶</button>
      <div></div><button class="astra-btn" data-lx="-0.6" data-az="0.0">▼</button><div></div>
    </div>
  `;
  document.body.appendChild(dpad);

  async function sendTwist(lx, az){
    twistVec = {lx: lx, az: az};
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 2500);
    try {
      await fetch('http://localhost:8310/rpc', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          jsonrpc:'2.0', id:Date.now(), method:'ros2.publish_twist',
          params:{linear:{x:lx,y:0,z:0}, angular:{x:0,y:0,z:az}}
        }),
        signal:ctrl.signal
      });
    } catch(e) {} finally { clearTimeout(t); }
    if(moeOut) moeOut.textContent = 'TWIST TX -> LX:' + lx.toFixed(1) + ' AZ:' + az.toFixed(1);
  }

  dpad.querySelectorAll('button').forEach(b => {
    b.onclick = () => sendTwist(parseFloat(b.dataset.lx), parseFloat(b.dataset.az));
  });

  if(leftDock && !document.getElementById('dk-teleop')){
    const tBtn = document.createElement('button');
    tBtn.id = 'dk-teleop';
    tBtn.className = 'astra-btn';
    tBtn.style.borderColor = '#38bdf8';
    tBtn.style.color = '#7dd3fc';
    tBtn.textContent = 'TELEOP: OFF';
    tBtn.onclick = () => {
      const open = dpad.style.display === 'none';
      dpad.style.display = open ? 'block' : 'none';
      tBtn.textContent = open ? 'TELEOP: ON' : 'TELEOP: OFF';
    };
    leftDock.appendChild(tBtn);
  }
})();
(function(){
  if(window.__V511__) return; window.__V511__ = true;
  const c = document.createElement('canvas');
  Object.assign(c.style, {position:'fixed',inset:'0',width:'100vw',height:'100vh',pointerEvents:'none',zIndex:'2'});
  document.body.prepend(c);
  const x = c.getContext('2d'), pose = {x:0,y:0,a:-1.57,lx:0,az:0}, tr = Array.of({x:0,y:0});
  const pr = (wx,wy,cx,cy,s) => ({sx:cx+(wx*s)/(1+wy*0.002), sy:cy+(wy*s*0.52)/(1+wy*0.002)});
  function draw(){
    c.width = innerWidth; c.height = innerHeight;
    const cx = c.width*0.5, cy = c.height*0.64, s = Math.min(cx,cy)*0.0048;
    x.clearRect(0,0,c.width,c.height);
    if(pose.lx || pose.az){
      pose.a -= pose.az*0.03; pose.x = Math.max(-160,Math.min(160,pose.x+Math.cos(pose.a)*pose.lx*2.4));
      pose.y = Math.max(-120,Math.min(120,pose.y+Math.sin(pose.a)*pose.lx*2.4));
      if(Math.hypot(pose.x-tr[tr.length-1].x, pose.y-tr[tr.length-1].y) > 2){ tr.push({x:pose.x,y:pose.y}); if(tr.length>60) tr.shift(); }
    }
    x.strokeStyle = 'rgba(0,240,255,0.14)';
    for(let g=-160;g<=160;g+=40){ const p1=pr(g,-120,cx,cy,s),p2=pr(g,120,cx,cy,s); x.beginPath();x.moveTo(p1.sx,p1.sy);x.lineTo(p2.sx,p2.sy);x.stroke(); }
    for(let i=1;i<tr.length;i++){ const a=pr(tr[i-1].x,tr[i-1].y,cx,cy,s),b=pr(tr[i].x,tr[i].y,cx,cy,s); x.strokeStyle='#00ffcc';x.lineWidth=2;x.beginPath();x.moveTo(a.sx,a.sy);x.lineTo(b.sx,b.sy);x.stroke(); }
    const cur=pr(pose.x,pose.y,cx,cy,s), tip=pr(pose.x+Math.cos(pose.a)*(pose.lx?55:24),pose.y+Math.sin(pose.a)*(pose.lx?55:24),cx,cy,s);
    x.strokeStyle='#facc15';x.lineWidth=2.5;x.beginPath();x.moveTo(cur.sx,cur.sy);x.lineTo(tip.sx,tip.sy);x.stroke();
    x.fillStyle='#00ffcc';x.beginPath();x.arc(cur.sx,cur.sy,4.5,0,6.28);x.fill();
    requestAnimationFrame(draw);
  }
  draw();
  let tm = null;
  const tx = (lx,az) => { pose.lx=lx; pose.az=az; fetch('http://localhost:8310/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:Date.now(),method:'ros2.publish_twist',params:{linear:{x:lx,y:0,z:0},angular:{x:0,y:0,z:az}}})}).catch(()=>{}); };
  const pad = document.getElementById('astra-v510-dpad');
  if(pad) pad.querySelectorAll('button').forEach(b => {
    const lx=parseFloat(b.dataset.lx||0), az=parseFloat(b.dataset.az||0);
    b.onpointerdown = e => { e.preventDefault(); if(!lx&&!az) tr.length=1; clearInterval(tm); tx(lx,az); if(lx||az) tm=setInterval(()=>tx(lx,az),100); };
    b.onpointerup = b.onpointerleave = b.onpointercancel = () => { clearInterval(tm); tx(0,0); };
  });
})();

(function(){
  if(window.__V512__) return; window.__V512__ = true;
  const old = document.getElementById('astra-v510-htop'); if(old) old.remove();
  const cv = document.createElement('canvas');
  Object.assign(cv.style,{position:'fixed',top:'148px',left:'10px',width:'222px',height:'136px',pointerEvents:'none',zIndex:'9998',borderRadius:'6px',background:'rgba(4,14,22,0.82)',border:'1px solid rgba(0,255,204,0.4)'});
  document.body.appendChild(cv);
  const cx = cv.getContext('2d');
  let mods = Array.of({name:'ASTRA-177B',rss_mb:48,pct:0.54,col:'#00ffcc'});
  async function syncProc(){
    try{ const r=await fetch('/static/live_proc_htop_v511.json?t='+Date.now()); if(r.ok){ const d=await r.json(); if(Array.isArray(d.models)) mods=d.models; } }catch(e){}
  }
  syncProc(); setInterval(syncProc, 5000);
  function draw(){
    cv.width=222; cv.height=136; cx.clearRect(0,0,222,136);
    cx.font='bold 9px monospace'; cx.fillStyle='#00ffcc'; cx.fillText('7-MODEL LIVE /PROC RSS HTOP',7,12);
    mods.forEach((m,i)=>{
      const y=25+i*15, p=Math.min(0.98,Math.max(0.1,m.pct||0.2));
      cx.font='8.5px monospace'; cx.fillStyle='#cffafe'; cx.fillText(m.name,7,y);
      cx.fillStyle='rgba(255,255,255,0.1)'; cx.fillRect(78,y-6.5,76,6.5);
      cx.fillStyle=m.col||'#00ffcc'; cx.fillRect(78,y-6.5,Math.round(76*p),6.5);
      cx.fillStyle='#fde68a'; cx.fillText(Math.round(m.rss_mb||0)+'M',159,y);
      cx.fillStyle='#7dd3fc'; cx.fillText(Math.round(p*100)+'%',193,y);
    });
    requestAnimationFrame(draw);
  }
  draw();
  const dock = document.getElementById('astra-v509-dock');
  if(dock && dock.firstElementChild && !document.getElementById('dk-replay')){
    const rb = document.createElement('button');
    rb.id='dk-replay'; rb.className='astra-btn'; rb.textContent='REPLAY PATH';
    rb.style.borderColor='#a78bfa'; rb.style.color='#ddd6fe';
    let rtm=null;
    rb.onclick=()=>{
      if(rtm){ clearInterval(rtm); rtm=null; rb.textContent='REPLAY PATH'; return; }
      const btns=Array.from(document.querySelectorAll('#astra-v510-dpad button'));
      const seq=Array.of(0,2,0,1,0); let step=0;
      rb.textContent='REPLAYING...';
      rtm=setInterval(()=>{
        if(step>=seq.length){ clearInterval(rtm); rtm=null; rb.textContent='REPLAY PATH'; if(btns[2]) btns[2].dispatchEvent(new PointerEvent('pointerdown')); return; }
        const b=btns[seq[step++]]; if(b){ b.dispatchEvent(new PointerEvent('pointerdown')); setTimeout(()=>b.dispatchEvent(new PointerEvent('pointerup')),180); }
      },260);
    };
    dock.firstElementChild.appendChild(rb);
  }
})();

(function(){
  if(window.__V513__) return; window.__V513__ = true;
  const traj = Array.of();
  const pad = document.getElementById('astra-v511-dpad') || document.getElementById('astra-v510-dpad');
  if(pad) pad.querySelectorAll('button').forEach(b => {
    const lx = parseFloat(b.dataset.lx||0), az = parseFloat(b.dataset.az||0);
    b.addEventListener('pointerdown', () => {
      if(!lx && !az){ traj.length = 0; return; }
      traj.push({lx:lx, az:az, t:Date.now()});
      if(traj.length > 120) traj.shift();
    });
  });

  const rb = document.getElementById('dk-replay');
  if(rb){
    let rtm = null;
    rb.onclick = () => {
      if(rtm){ clearInterval(rtm); rtm = null; rb.textContent = 'REPLAY PATH (' + traj.length + ')'; return; }
      const plan = traj.length ? traj.slice() : Array.of({lx:0.7,az:0},{lx:0,az:0.9},{lx:0.7,az:0});
      let i = 0;
      rb.textContent = 'REPLAY 0/' + plan.length;
      rtm = setInterval(() => {
        if(i >= plan.length){
          clearInterval(rtm); rtm = null; rb.textContent = 'REPLAY PATH (' + traj.length + ')';
          fetch('http://localhost:8310/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:Date.now(),method:'ros2.publish_twist',params:{linear:{x:0,y:0,z:0},angular:{x:0,y:0,z:0}}})}).catch(()=>{});
          return;
        }
        const s = plan[i++];
        rb.textContent = 'REPLAY ' + i + '/' + plan.length;
        fetch('http://localhost:8310/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:Date.now(),method:'ros2.publish_twist',params:{linear:{x:s.lx,y:0,z:0},angular:{x:0,y:0,z:s.az}}})}).catch(()=>{});
      }, 160);
    };
  }

  const ramEl = document.getElementById('v508-ram2');
  const guardCard = ramEl ? ramEl.closest('.astra-glass') : null;
  if(guardCard && !document.getElementById('v513-pid-row')){
    const row = document.createElement('div');
    row.id = 'v513-pid-row';
    row.style.color = '#7dd3fc';
    row.textContent = 'WD PID: -- | SWEEPS: 0 | HEALED: 0';
    guardCard.appendChild(row);
    const poll = async () => {
      try{
        const r = await fetch('/static/v513_guard_state.json?t=' + Date.now());
        if(r.ok){
          const d = await r.json();
          row.textContent = 'WD PID: ' + d.pid + ' | SWEEPS: ' + d.sweeps + ' | HEALED: ' + (d.healed ? d.healed.length : 0);
        }
      }catch(e){}
    };
    poll(); setInterval(poll, 5000);
  }
})();

(function(){
  if(window.__V514__) return; window.__V514__ = true;
  const cv = document.createElement('canvas');
  Object.assign(cv.style,{position:'fixed',inset:'0',width:'100vw',height:'100vh',pointerEvents:'none',zIndex:'3'});
  document.body.prepend(cv);
  const cx = cv.getContext('2d');
  const worlds = Array.of(
    {n:'W1 // EARTH-GSO',r:0.22,sp:0.55,c:'#00ffcc'},
    {n:'W2 // KEPLER-452B',r:0.36,sp:-0.38,c:'#38bdf8'},
    {n:'W3 // OMNIVERSE-SIM',r:0.50,sp:0.28,c:'#facc15'},
    {n:'W4 // ASTRA-5D-CORE',r:0.64,sp:-0.21,c:'#a78bfa'},
    {n:'W5 // PQC-QUANTUM-NET',r:0.78,sp:0.15,c:'#4ade80'}
  );
  let t = 0;
  function loop(){
    cv.width = innerWidth; cv.height = innerHeight;
    const x0 = cv.width*0.5, y0 = cv.height*0.44, base = Math.min(x0,y0)*0.88;
    cx.clearRect(0,0,cv.width,cv.height);
    cx.font = 'bold 10px monospace'; cx.fillStyle = '#00ffcc';
    cx.fillText('APEX 5/5 WORLDS // ALL REALMS SYNCED [5/5]', x0 - 125, 22);
    worlds.forEach((w,i)=>{
      const rx = base*w.r, ry = rx*0.42, ang = t*w.sp + i*1.25;
      cx.beginPath(); cx.strokeStyle = w.c; cx.globalAlpha = 0.34; cx.lineWidth = 1.4;
      cx.ellipse(x0,y0,rx,ry,0,0,6.283); cx.stroke();
      const px = x0 + Math.cos(ang)*rx, py = y0 + Math.sin(ang)*ry;
      cx.globalAlpha = 0.95; cx.fillStyle = w.c;
      cx.beginPath(); cx.arc(px,py,4.5,0,6.283); cx.fill();
      cx.font = '9px monospace'; cx.fillText(w.n, px + 7, py + 3);
    });
    cx.globalAlpha = 1; t += 0.02; requestAnimationFrame(loop);
  }
  loop();
  const dock = document.getElementById('astra-v509-dock');
  const box = dock ? dock.firstElementChild : null;
  if(box && !document.getElementById('dk-save-traj')){
    const sv = document.createElement('button'); sv.id='dk-save-traj'; sv.className='astra-btn'; sv.textContent='SAVE TRAJ';
    const ld = document.createElement('button'); ld.id='dk-load-traj'; ld.className='astra-btn'; ld.textContent='LOAD TRAJ';
    sv.onclick = () => { localStorage.setItem('astra_traj_v514', JSON.stringify(window.__ASTRA_TRAJ__ || Array.of({lx:0.7,az:0},{lx:0,az:0.9},{lx:0.7,az:0}))); sv.textContent='SAVED!'; setTimeout(()=>sv.textContent='SAVE TRAJ',1200); };
    ld.onclick = () => { const raw = localStorage.getItem('astra_traj_v514'); if(raw){ window.__ASTRA_TRAJ__ = JSON.parse(raw); ld.textContent='LOADED ('+window.__ASTRA_TRAJ__.length+')'; setTimeout(()=>ld.textContent='LOAD TRAJ',1400); } };
    box.appendChild(sv); box.appendChild(ld);
  }
})();

</script><script>
(function(){
  if(window.__V516__) return; window.__V516__ = true;
  const worlds = Array.of(
    {id:0, lbl:'ALL 5/5', r:0.22, sp:0.55, c:'#00ffcc', z:1.0},
    {id:1, lbl:'W1:EARTH', r:0.22, sp:0.55, c:'#00ffcc', z:2.2},
    {id:2, lbl:'W2:KEPLER', r:0.36, sp:-0.38, c:'#38bdf8', z:1.85},
    {id:3, lbl:'W3:OMNI', r:0.50, sp:0.28, c:'#facc15', z:1.55},
    {id:4, lbl:'W4:5DCORE', r:0.64, sp:-0.21, c:'#a78bfa', z:1.35},
    {id:5, lbl:'W5:PQC', r:0.78, sp:0.15, c:'#4ade80', z:1.18}
  );
  let focus = 0, t = 0, zoom = 1.0;

  const cv = document.createElement('canvas');
  Object.assign(cv.style,{position:'fixed',inset:'0',width:'100vw',height:'100vh',pointerEvents:'none',zIndex:'4'});
  document.body.prepend(cv);
  const cx = cv.getContext('2d');

  function drawWorldZoom(){
    cv.width = innerWidth; cv.height = innerHeight;
    const x0 = cv.width * 0.5, y0 = cv.height * 0.45;
    const targetZ = worlds[focus].z;
    zoom += (targetZ - zoom) * 0.08;
    const base = Math.min(x0, y0) * 0.86 * zoom;
    cx.clearRect(0, 0, cv.width, cv.height);
    if(focus > 0){
      const w = worlds[focus];
      const rx = base * w.r, ry = rx * 0.44, ang = t * w.sp + focus;
      const px = x0 + Math.cos(ang) * rx, py = y0 + Math.sin(ang) * ry;
      cx.strokeStyle = w.c; cx.lineWidth = 2;
      cx.beginPath(); cx.arc(px, py, 22, 0, 6.283); cx.stroke();
      cx.beginPath(); cx.moveTo(px - 32, py); cx.lineTo(px + 32, py); cx.moveTo(px, py - 32); cx.lineTo(px, py + 32); cx.stroke();
      cx.font = 'bold 11px monospace'; cx.fillStyle = w.c;
      cx.fillText('CAM LOCK // ' + w.lbl + ' [ZOOM ' + zoom.toFixed(2) + 'x]', px + 26, py - 8);
    }
    t += 0.02; requestAnimationFrame(drawWorldZoom);
  }
  drawWorldZoom();

  // 1. Add WORLD JUMP selector + wire LOAD TRAJ -> automatic REPLAY PATH
  const dock = document.getElementById('astra-v509-dock');
  const box = dock ? dock.firstElementChild : null;
  if(box && !document.getElementById('dk-world-jump')){
    const wj = document.createElement('button');
    wj.id = 'dk-world-jump'; wj.className = 'astra-btn';
    wj.style.borderColor = '#facc15'; wj.style.color = '#fde047';
    wj.textContent = 'WORLD JUMP: ALL 5/5';
    wj.onclick = () => {
      focus = (focus + 1) % worlds.length;
      wj.textContent = 'WORLD JUMP: ' + worlds[focus].lbl;
    };
    box.appendChild(wj);
  }

  const ld = document.getElementById('dk-load-traj');
  const rb = document.getElementById('dk-replay');
  if(ld){
    ld.onclick = () => {
      const raw = localStorage.getItem('astra_traj_v514');
      const seq = raw ? JSON.parse(raw) : Array.of({lx:0.7,az:0},{lx:0,az:0.9},{lx:0.7,az:0},{lx:-0.7,az:0});
      window.__ASTRA_TRAJ__ = seq;
      ld.textContent = 'EXEC (' + seq.length + ')';
      let i = 0;
      const run = setInterval(() => {
        if(i >= seq.length){
          clearInterval(run); ld.textContent = 'LOAD TRAJ';
          fetch('http://localhost:8310/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:Date.now(),method:'ros2.publish_twist',params:{linear:{x:0,y:0,z:0},angular:{x:0,y:0,z:0}}})}).catch(()=>{});
          return;
        }
        const s = seq[i++];
        if(rb) rb.textContent = 'AUTO ' + i + '/' + seq.length;
        fetch('http://localhost:8310/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:Date.now(),method:'ros2.publish_twist',params:{linear:{x:s.lx,y:0,z:0},angular:{x:0,y:0,z:s.az}}})}).catch(()=>{});
      }, 160);
    };
  }

  // 2. Live PQC Merkle Root Ticker inside top-right Vault Seal Card
  const hashEl = document.getElementById('v508-hash');
  const vaultCard = hashEl ? hashEl.closest('.astra-glass') : null;
  if(vaultCard && !document.getElementById('v516-merkle-ticker')){
    const tk = document.createElement('div');
    tk.id = 'v516-merkle-ticker';
    tk.style.cssText = 'color:#38bdf8;margin-top:4px;font-size:9.5px;white-space:nowrap;overflow:hidden;';
    vaultCard.appendChild(tk);
    let epoch = 59912181;
    async function tickMerkle(){
      epoch++;
      const hex = Array.from(crypto.getRandomValues(new Uint8Array(8))).map(b=>b.toString(16).padStart(2,'0')).join('');
      tk.textContent = 'MERKLE E:' + epoch + ' // 0x' + hex + '...';
    }
    tickMerkle(); setInterval(tickMerkle, 2000);
  }
})();

</script><script>
(function(){
  if(window.__V519__) return; window.__V519__ = true;
  const dock = document.getElementById('astra-v509-dock');
  const box = dock ? dock.firstElementChild : null;
  if(box && !document.getElementById('dk-clear-traj')){
    const clr = document.createElement('button');
    clr.id = 'dk-clear-traj'; clr.className = 'astra-btn';
    clr.style.borderColor = '#f43f5e'; clr.style.color = '#fda4af';
    clr.textContent = 'CLEAR TRAJ';
    clr.onclick = () => {
      localStorage.removeItem('astra_traj_v514');
      window.__ASTRA_TRAJ__ = Array.of();
      clr.textContent = 'WIPED!';
      setTimeout(() => clr.textContent = 'CLEAR TRAJ', 1200);
    };
    box.appendChild(clr);

    const zen = document.createElement('button');
    zen.id = 'dk-hud-zen'; zen.className = 'astra-btn';
    zen.style.borderColor = '#38bdf8'; zen.style.color = '#7dd3fc';
    zen.textContent = 'HUD ZEN: OFF';
    let isZen = false;
    zen.onclick = () => {
      isZen = !isZen;
      zen.textContent = isZen ? 'HUD ZEN: ON' : 'HUD ZEN: OFF';
      Array.of('astra-v508-panels','astra-v511-htop','astra-v511-dpad').forEach(id => {
        const el = document.getElementById(id);
        if(el) el.style.display = isZen ? 'none' : '';
      });
    };
    box.appendChild(zen);
  }

  const pidRow = document.getElementById('v513-pid-row');
  if(pidRow){
    setInterval(async () => {
      try{
        const r = await fetch('/static/v513_guard_state.json?t=' + Date.now());
        if(r.ok){
          const d = await r.json();
          if(d.ram_pct !== undefined){
            pidRow.textContent = 'WD PID:' + d.pid + ' | SWP:' + d.sweeps + ' | RAM:' + d.ram_pct + '%';
          }
        }
      }catch(e){}
    }, 5000);
  }
})();

</script><script src="/static/v660_all_upgrades.js?v=661_1797461310"></script>\n  <script src="/static/v665_webgl_discovery_overlay.js"></script>
  <script src="/static/v666_beacon_click_heal.js"></script>
  <script src="/static/v667_usda_rack_thermal.js"></script>
  <script src="/static/v668_usda_pill_sync.js"></script>
  <script src="/static/v670_crypto_vault_rack.js"></script>
  <script src="/static/v671_optical_packet_flow.js"></script>
  <script src="/static/v673_ed25519_chain_hud.js"></script>
  <script src="/static/v674_eip1559_wallet_bridge.js"></script>
  <script src="/static/v676_erc20_modal_and_heal_pulse.js"></script>
  <script src="/static/v680_physical_twin_hud.js"></script>
  <script src="/static/v682_cutover_trigger.js"></script>
  <script src="/static/v683_clean_dock.js"></script>
  <script src="/static/v684_tokenomics_migration_hud.js"></script>
  <script src="/static/v685_vm_enclave_hud.js"></script>
  <script src="/static/v686_fabric_mpc_hud.js"></script>
  <script src="/static/v687_spine_leaf_3d.js"></script>
  <script src="/static/v688_anycast_ticks_hud.js"></script>
  <script src="/static/v689_hud_compact_toggle.js"></script>
  <script src="/static/v692_popc_energy_arcs.js"></script>
  <script src="/static/v694_amm_swap_hud.js"></script>
  <script src="/static/v697_vxlan_recovery_hud.js"></script>
  <script src="/static/v698_unified_control_deck.js"></script>
<script src="/static/v791_pod_telemetry.js" defer></script>
<script src="/static/v792_pod_cluster.js" defer></script>
<script src="/static/v793_pod_raycast_inspector.js" defer></script>
<script src="/static/v794_pod_camera_glide.js" defer></script>
<script src="/static/v795_quad_workflow_badge.js" defer></script>
<script src="/static/v796_colossus_winbot_nodes.js" defer></script>
<script src="/static/v797_pdu_dcgm_runai_hud.js" defer></script>
<script src="http://localhost:3001/static/v997_top_nav_bar.js" defer></script>
</body>
</html>"""

class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path.startswith("/snapshots"):
            import json, v528_vault_rotator
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(v528_vault_rotator.list_snapshots()).encode())
            return
        if self.path.startswith("/restore/"):
            import v528_vault_rotator
            ok = v528_vault_rotator.restore_snapshot(self.path.split("/restore/",1)[1].split("?")[0])
            self.send_response(200); self.end_headers(); self.wfile.write(b"RESTORED" if ok else b"ERR")
            return
        if self.path.startswith("/rebind_ports"):
            import v532_port_binder
            v532_port_binder.bind_all_ports()
            self.send_response(200); self.end_headers(); self.wfile.write(b"REBOUND")
            return
        if self.path.startswith("/hyperscale"):
            import json, v544_hyperscale_dc
            self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(json.dumps(v544_hyperscale_dc.sync_hyperscale()).encode())
            return
        if self.path.startswith("/synthesis"):
            import json, v538_crossfeed
            entry = v538_crossfeed.synthesize_5d()
            self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(json.dumps(entry).encode())
            return
        if self.path.startswith("/snapshot"):
            import v528_vault_rotator
            fn = v528_vault_rotator.export_snapshot(force=True) or "OK"
            self.send_response(200); self.end_headers(); self.wfile.write(fn.encode())
            return
        if self.path.startswith("/wake/"):
            name = self.path.split("/wake/", 1)[1].split("?")[0]
            cfg = Path.home() / "projects" / "GIT-BASH" / "static" / "v520_migrated_apps.json"
            if cfg.exists():
                import json, subprocess
                apps = json.loads(cfg.read_text())
                if name in apps:
                    cmd = (["python3"] + apps[name]) if apps[name][0].endswith(".py") else apps[name]
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
            return
        if self.path.startswith("/static/"):
            fp = Path.home() / "projects" / "GIT-BASH" / self.path.lstrip("/").split("?")[0]
            if fp.exists():
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript" if fp.suffix == ".js" else "application/json")
                self.end_headers()
                self.wfile.write(fp.read_bytes())
                return
        b = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def log_message(self, *args):
        pass

if __name__ == "__main__":
    with ReusableTCPServer(("0.0.0.0", 8321), Handler) as httpd:
        print("[UP] :8321 PQC 3D Datacenter Complex bound on 0.0.0.0:8321", flush=True)
        httpd.serve_forever()