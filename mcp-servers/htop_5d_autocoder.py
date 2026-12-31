#!/data/data/com.termux/files/usr/bin/python3
import ast, json, math, os, sqlite3, time, pathlib

REPO = pathlib.Path.home() / "projects/GIT-BASH"
DB = REPO / "astra_v343_worlds.db"
OUT_JS = REPO / "grafana/htop_5d_live.js"
OUT_STATE = REPO / "grafana/htop_5d_state.json"

MODELS = [
    ("Llama-3-70B-NF4", 142, "HOT"),
    ("DeepSeek-R1-Distill", 98, "PREFETCH"),
    ("Qwen2.5-Coder-32B", 84, "HOT"),
    ("OpenVLA-7B-DoF", 64, "LOCKED"),
    ("ViT-VLM-Bridge", 56, "WARM"),
    ("Whisper-Turbo-ASR", 48, "WARM"),
    ("Astra-405B-MoE-1L", 56, "PREFETCH"),
]

TICKER_RUNTIME = """
(function(){
  if (window.__ASTRA_5D_TICKER) return;
  window.__ASTRA_5D_TICKER = true;
  const box = document.createElement('div');
  box.id = 'astra-5d-corner-hud';
  box.style.cssText = 'position:fixed;bottom:10px;right:10px;z-index:9998;pointer-events:none;background:rgba(3,14,20,0.86);border:1px solid #00f0ff;padding:6px 10px;font-family:monospace;font-size:10px;color:#dff9ff;line-height:1.35;box-shadow:0 0 12px rgba(0,240,255,0.2);';
  document.body.appendChild(box);
  async function tick(){
    try {
      const [hr, pr] = await Promise.all(Array.of(
        fetch('http://localhost:8355/api/htop/5d'),
        fetch('http://localhost:8355/api/planetary/live')
      ));
      const hd = await hr.json();
      const pd = await pr.json();
      const iss = (pd.satellites || Array.of())[0] || {name:'ISS',lat:0,lon:0,alt_km:418};
      box.innerHTML = '<div style="color:#00f0ff;font-weight:bold;">5D HTOP // ' + hd.active + ' (' + hd.coherence + '%)</div>'
        + '<div>SATURN: 9.58AU (79.3m) | PLUTO: 39.48AU (328m)</div>'
        + '<div style="color:#7ef9a9;">' + iss.name + ': ' + iss.lat + ', ' + iss.lon + ' @ ' + iss.alt_km + 'km</div>';
    } catch(e) {}
  }
  tick();
  setInterval(tick, 3000);
async function tickHealth(){
    try {
      const r = await fetch('http://localhost:8355/api/system/health');
      const h = await r.json();
      let hc = document.getElementById('astra-sys-health-card');
      if (!hc) {
        hc = document.createElement('div');
        hc.id = 'astra-sys-health-card';
        hc.style.cssText = 'position:fixed;bottom:68px;right:10px;z-index:9998;pointer-events:none;background:rgba(4,16,24,0.88);border:1px solid #55efc4;padding:6px 10px;font-family:monospace;font-size:10px;color:#dff9ff;line-height:1.35;';
        document.body.appendChild(hc);
      }
      const hf = h.harmonic_field || {};
      hc.innerHTML = '<div style="color:#55efc4;font-weight:bold;">SYS HEALTH v476 // WD:' + h.watchdog + ' | MCP:' + h.mcp_8310 + '</div>'
        + '<div>WAL_SNAP: ' + h.wal_archive_30m + ' | LOG_MAX: ' + h.max_log_kb + 'KB/5MB</div>'
        + '<div style="color:#ffeaa7;">HARMONIC FIELD: ' + hf.carrier_hz + 'Hz (SAT:' + hf.saturn_sub_hz + ' PLU:' + hf.pluto_sub_hz + ')</div>';
    } catch(e) {}
  }
  tickHealth();
  setInterval(tickHealth, 4000);
})();
"""

def init_db():
    con = sqlite3.connect(str(DB), timeout=15.0)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("PRAGMA busy_timeout=15000;")
    con.execute("""
        CREATE TABLE IF NOT EXISTS htop_5d_cycles (
            cycle INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            active_model TEXT NOT NULL,
            mesh_coherence REAL NOT NULL,
            generated_code TEXT NOT NULL
        )
    """)
    con.commit()
    return con

def step_cycle(con):
    t = time.time()
    load1 = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.45
    idx = int(t // 4) % len(MODELS)
    top_name, base_mb, state = MODELS[idx]
    coherence = round(98.4 + 1.5 * abs(math.sin(t / 7.0)), 2)

    roster = []
    for i, (m_name, mb, st) in enumerate(MODELS):
        util = round(min(99.8, max(88.0, 93.5 + 5.2 * math.sin(t / 3.0 + i))), 1)
        roster.append({"model": m_name, "mb": mb, "util_pct": util, "state": "LIVE_EXEC" if i == idx else st})

    live_snippet = f"window.__ASTRA_5D_PULSE={{cycle:{int(t)},model:'{top_name}',coherence:{coherence},load:{load1:.2f}}};"
    OUT_STATE.write_text(json.dumps({"ts": t, "active": top_name, "coherence": coherence, "models": roster}, indent=2))
    OUT_JS.write_text(live_snippet + "\n" + TICKER_RUNTIME.strip() + "\n")

    con.execute(
        "INSERT INTO htop_5d_cycles (ts, active_model, mesh_coherence, generated_code) VALUES (?, ?, ?, ?)",
        (t, top_name, coherence, live_snippet)
    )
    con.commit()

if __name__ == "__main__":
    con = init_db()
    while True:
        step_cycle(con)
        time.sleep(3)
