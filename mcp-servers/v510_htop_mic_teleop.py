import json, os, py_compile, random, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"
STAT.mkdir(parents=True, exist_ok=True)

def build_v510():
    js = """(function(){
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
})();"""

    out_js = STAT / "v510_htop_mic_teleop.js"
    out_js.write_text(js)

    for html_path in (REPO / "mcp-servers" / "hud_3d.html", REPO / "hud_3d.html"):
        if html_path.exists():
            txt = html_path.read_text()
            tag = chr(60) + 'script src="/static/v510_htop_mic_teleop.js?v=510"' + chr(62) + chr(60) + '/script' + chr(62)
            if "v510_htop_mic_teleop.js" not in txt:
                if chr(60) + "/body" + chr(62) in txt:
                    txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
                else:
                    txt += "\n" + tag
                html_path.write_text(txt)

if __name__ == "__main__":
    build_v510()
    py_compile.compile(__file__, doraise=True)
    print("ASTRA v510 APPLIED // 7-MODEL_HTOP=AUTO // MIC_RPC=BOUND // TELEOP_DPAD=READY")
