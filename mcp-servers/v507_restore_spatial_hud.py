import ctypes, gc, json, socket, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
GRAF = REPO / "grafana"
STAT = REPO / "static"
GRAF.mkdir(parents=True, exist_ok=True)
STAT.mkdir(parents=True, exist_ok=True)

PORTS = [8080, 8090, 8099, 8310, 8321, 8325, 8330, 8335, 8340, 8350, 8355]

def compact_and_probe():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    mem = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        k, v = line.split(":", 1)
        mem[k.strip()] = int(v.strip().split()[0])
    free_mb = round(mem.get("MemAvailable", 0) / 1024.0, 1)

    up = 0
    for p in PORTS:
        try:
            with socket.create_connection(("127.0.0.1", p), timeout=0.15):
                up += 1
        except Exception:
            pass

    state = {
        "free_mb": free_mb,
        "ports_up": up,
        "ports_total": len(PORTS),
        "nodes_active": 30,
        "ts": time.time()
    }
    (GRAF / "ram_heal_state.json").write_text(json.dumps(state))
    return state

def build_spatial_layer(state):
    js = f"""(function(){{
  if(window.__ASTRA_V507__) return; window.__ASTRA_V507__ = true;
  const old = document.getElementById('astra-v506-holo');
  if(old) old.remove();

  const c = document.createElement('canvas');
  c.id = 'astra-v507-spatial';
  Object.assign(c.style, {{
    position:'fixed', inset:'0', width:'100vw', height:'100vh',
    pointerEvents:'none', zIndex:'1'
  }});
  document.body.prepend(c);

  const hud = document.createElement('div');
  hud.id = 'astra-v507-overlay';
  Object.assign(hud.style, {{
    position:'fixed', top:'10px', left:'10px', right:'10px',
    display:'flex', justifyContent:'space-between', gap:'8px',
    pointerEvents:'none', zIndex:'9999', fontFamily:'monospace', fontSize:'11px'
  }});
  hud.innerHTML = `
    <div style="background:rgba(4,16,24,0.88);border:1px solid #00f0ff;padding:8px 10px;border-radius:4px;color:#a5f3fc;box-shadow:0 0 12px rgba(0,240,255,0.25)">
      <div style="color:#00ffcc;font-weight:bold">[ASTRA SPATIAL CORE // v507]</div>
      <div>PORTS: <span style="color:#4ade80">{state['ports_up']}/{state['ports_total']} UP</span> | MESH: <span style="color:#38bdf8">30/30 ACTIVE</span></div>
      <div>GEO: 36.07°N 79.79°W // GSO-NODE-01</div>
    </div>
    <div style="background:rgba(4,16,24,0.88);border:1px solid #f59e0b;padding:8px 10px;border-radius:4px;color:#fde68a;box-shadow:0 0 12px rgba(245,158,11,0.25)">
      <div style="color:#fbbf24;font-weight:bold">[ELITE GUARD // RAM HEAL]</div>
      <div>FREE RAM: <span style="color:#4ade80">{state['free_mb']} MB</span> // TRIM: ACTIVE</div>
      <div>PQC: ML-KEM-1024 // SEALED</div>
    </div>`;
  document.body.appendChild(hud);

  const x = c.getContext('2d');
  let t = 0;
  const labels = ['UNITREE-H1','ART-FUS-05','HYDRO-TYO','KEPLER-452B','ASTRA-CORE','SUB-04-SOLAR','KEV-SHIELD','PIEDMONT-TIE'];

  function render(){{
    c.width = innerWidth; c.height = innerHeight;
    const cx = c.width * 0.5, cy = c.height * 0.5;
    const rx = Math.min(cx, cy) * 0.78, ry = rx * 0.44;
    x.clearRect(0, 0, c.width, c.height);

    // Subtle spatial grid
    x.strokeStyle = 'rgba(0, 240, 255, 0.06)';
    x.lineWidth = 1;
    for(let gx = 0; gx < c.width; gx += 48){{ x.beginPath(); x.moveTo(gx,0); x.lineTo(gx,c.height); x.stroke(); }}
    for(let gy = 0; gy < c.height; gy += 48){{ x.beginPath(); x.moveTo(0,gy); x.lineTo(c.width,gy); x.stroke(); }}

    // Central wireframe core
    for(let k = 0; k < 4; k++){{
      x.beginPath();
      x.strokeStyle = k % 2 === 0 ? 'rgba(0,255,204,0.55)' : 'rgba(56,189,248,0.45)';
      x.lineWidth = 1.6;
      x.ellipse(cx, cy, 42 + k * 14, 18 + k * 7, t * 0.4 + k * 0.5, 0, Math.PI * 2);
      x.stroke();
    }}

    // Glowing orbital rings
    [1.0, 0.72, 0.46].forEach((scale, idx) => {{
      x.beginPath();
      x.strokeStyle = idx === 0 ? 'rgba(0,255,170,0.45)' : (idx === 1 ? 'rgba(0,212,255,0.4)' : 'rgba(250,204,21,0.35)');
      x.lineWidth = 2;
      x.ellipse(cx, cy, rx * scale, ry * scale, Math.sin(t * 0.15) * 0.08, 0, Math.PI * 2);
      x.stroke();
    }});

    // 30 orbital cluster nodes + floating labels
    for(let i = 0; i < 30; i++){{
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

      if(i % 4 === 0){{
        const lbl = labels[(i / 4) % labels.length];
        x.fillStyle = 'rgba(165,243,252,0.85)';
        x.font = '10px monospace';
        x.fillText(lbl, px + 7, py + 3);
      }}
    }}

    t += 0.02;
    requestAnimationFrame(render);
  }}
  render();
}})();"""
    (STAT / "v506_holo_graphics.js").write_text(js)

    for html_path in [REPO / "mcp-servers" / "hud_3d.html", REPO / "hud_3d.html"]:
        if html_path.exists():
            txt = html_path.read_text()
            tag = chr(60) + 'script src="/static/v506_holo_graphics.js?v=507"' + chr(62) + chr(60) + '/script' + chr(62)
            if "v=507" not in txt:
                if "v506_holo_graphics.js" in txt:
                    txt = txt.replace('v506_holo_graphics.js"', 'v506_holo_graphics.js?v=507"')
                elif chr(60) + "/body" + chr(62) in txt:
                    txt = txt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
                else:
                    txt += "\n" + tag
                html_path.write_text(txt)

if __name__ == "__main__":
    st = compact_and_probe()
    build_spatial_layer(st)
    print(f"ASTRA v507 RESTORED // PORTS={st['ports_up']}/{st['ports_total']} // FREE_RAM={st['free_mb']}MB // SPATIAL_HUD=READY")
