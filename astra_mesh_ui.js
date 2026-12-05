(function() {
  const API = "http://127.0.0";
  const panel = t => {
    const el = [...document.querySelectorAll("*")].find(e => !e.children.length && e.textContent.trim() === t);
    return el ? el.parentElement.parentElement : null;
  };
  let ang = 0, plist = [];

  function drawHolo(cv) {
    const r = cv.getBoundingClientRect();
    if (r.width) {
      cv.width = r.width; cv.height = 140;
      const c = cv.getContext("2d"), cx = r.width / 2, cy = 70;
      c.clearRect(0, 0, r.width, 140);
      c.strokeStyle = "rgba(0,240,255,0.22)";
      [45, 95, 140].forEach(rx => { c.beginPath(); c.ellipse(cx, cy, rx, rx * 0.36, 0, 0, 6.29); c.stroke(); });
      c.fillStyle = "#00f0ff"; c.beginPath(); c.arc(cx, cy, 4, 0, 6.29); c.fill();
      plist.forEach((n, i) => {
        const a = ang + (i / Math.max(1, plist.length)) * 6.283;
        const x = cx + Math.cos(a) * 130, y = cy + Math.sin(a) * 46, on = n.status === "ONLINE";
        c.strokeStyle = on ? "rgba(0,255,136,0.4)" : "rgba(0,240,255,0.1)";
        c.beginPath(); c.moveTo(cx, cy); c.lineTo(x, y); c.stroke();
        c.fillStyle = on ? "#00ff88" : "#0088aa";
        c.beginPath(); c.arc(x, y, on ? 4 : 2.5, 0, 6.29); c.fill();
        if (on || Math.sin(a) > 0.5) { c.font = "10px monospace"; c.fillText(":" + n.port, x + 5, y + 3); }
      });
    }
    ang += 0.015; requestAnimationFrame(() => drawHolo(cv));
  }

  async function sync() {
    try {
      const d = await (await fetch(API, { cache: "no-store" })).json();
      if (!d || !d.ok) return;
      plist = d.port_map || [];
      const rp = panel("ENDPOINT RADAR");
      if (rp) {
        let g = document.getElementById("astraPortGrid") || Object.assign(document.createElement("div"), { id: "astraPortGrid" });
        g.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(86px,1fr));gap:4px;margin-top:6px;max-height:105px;overflow-y:auto;font:10px monospace;";
        g.innerHTML = plist.map(p => `<div onclick="window.open('http://127.0.0.1:${p.port}')" style="cursor:pointer;padding:3px 5px;background:#06111e;border:1px solid ${p.status==="ONLINE"?"#00ff88":"#16324a"};color:${p.status==="ONLINE"?"#00ff88":"#6889a8"};display:flex;justify-content:space-between;"><span>:${p.port}</span><span>${p.status==="ONLINE"?"LIVE":"OPEN"}</span></div>`).join("");
        if (!g.parentElement) rp.appendChild(g);
      }
      const hp = panel("3D HOLOGRAM CORE");
      if (hp && !document.getElementById("astraHoloCv")) {
        const cv = Object.assign(document.createElement("canvas"), { id: "astraHoloCv" });
        cv.style.cssText = "width:100%;height:140px;display:block;margin-top:4px;background:#030914;border:1px solid #0f2b46;";
        hp.firstElementChild.insertAdjacentElement("afterend", cv);
        drawHolo(cv);
      }
      const wp = panel("WORKFLOW MATRIX");
      if (wp && d.workflows && !wp.dataset.ok) {
        wp.dataset.ok = "1";
        const box = Object.assign(document.createElement("div"), { id: "astraWfBox" });
        box.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:4px;margin-top:6px;max-height:110px;overflow-y:auto;font:10px monospace;";
        box.innerHTML = d.workflows.map(w => `<div style="display:flex;justify-content:space-between;align-items:center;padding:3px 5px;background:#071322;border:1px solid #163859;color:#cde7ff;"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:110px;">${w.name}</span><button data-cmd="${w.cmd}" onclick="const i=document.querySelector('input[placeholder*=Command]');if(i){i.value=this.dataset.cmd;i.dispatchEvent(new Event('input',{bubbles:true}));}" style="background:#00334d;color:#00f0ff;border:1px solid #00f0ff;font-size:9px;padding:1px 4px;cursor:pointer;">LOAD</button></div>`).join("");
        wp.appendChild(box);
      }
    } catch (e) {}
  }
  setInterval(sync, 3000); sync();

  async function syncLedger() {
    try {
      const d = await (await fetch("http://127.0.0.1:8170/api/ledger", { cache: "no-store" })).json();
      const lp = panel("PERSISTENT LEDGER");
      if (!d || !d.ok || !lp) return;
      let box = document.getElementById("astraLedgerBox") || Object.assign(document.createElement("div"), { id: "astraLedgerBox" });
      box.style.cssText = "margin-top:6px;max-height:95px;overflow-y:auto;font:10px monospace;color:#9ad8ff;";
      box.innerHTML = d.entries.map(e => `<div style="padding:2px 4px;border-bottom:1px solid #0e2438;">#${e.seq} | NODES:${e.up}/${e.total} | LOAD:${e.load} | RAM:${e.ram} | [${e.active.slice(0,6).join(",")}...]</div>`).join("");
      if (!box.parentElement) lp.appendChild(box);
    } catch (e) {}
  }
  setInterval(syncLedger, 10000); syncLedger();

  function wireRunAll() {
    const btn = [...document.querySelectorAll("button, span, a")].find(e => e.textContent.trim() === "RUN ALL");
    if (!btn || btn.dataset.wired) return;
    btn.dataset.wired = "1";
    btn.style.cursor = "pointer";
    btn.addEventListener("click", async () => {
      btn.textContent = "RUNNING...";
      try {
        const d = await (await fetch("http://127.0.0.1:8170/api/run-all", { cache: "no-store" })).json();
        const gp = panel("GUARD & CONSOLE");
        const pre = gp ? gp.querySelector("pre, textarea, div") : null;
        if (d && d.ok) {
          btn.textContent = `LIVE (${d.launched})`;
          if (pre) pre.textContent += `\n[RUN ALL] Launched ${d.launched} workflows: ${d.names.join(", ")}`;
        }
      } catch (e) { btn.textContent = "RUN ALL"; }
    });
  }
  setInterval(wireRunAll, 2000); wireRunAll();

  function wirePortFilter() {
    const rp = panel("ENDPOINT RADAR");
    if (!rp || document.getElementById("astraPortSearch")) return;
    const bar = document.createElement("div");
    bar.style.cssText = "display:flex;gap:4px;margin-top:4px;";
    bar.innerHTML = `<input id="astraPortSearch" placeholder="Filter port or workflow (e.g. 809, genius, mesh)..." style="flex:1;background:#040d18;color:#00f0ff;border:1px solid #163859;font:10px monospace;padding:3px 6px;"><button id="astraPullFiltered" style="background:#00334d;color:#00ff88;border:1px solid #00ff88;font:10px monospace;padding:2px 6px;cursor:pointer;">PULL MATCH</button>`;
    rp.insertBefore(bar, document.getElementById("astraPortGrid"));
    const inp = document.getElementById("astraPortSearch");
    inp.addEventListener("input", () => {
      const q = inp.value.trim().toLowerCase();
      document.querySelectorAll("#astraPortGrid > div").forEach(c => {
        c.style.display = (!q || c.textContent.toLowerCase().includes(q)) ? "flex" : "none";
      });
    });
    document.getElementById("astraPullFiltered").onclick = async () => {
      const visible = [...document.querySelectorAll("#astraPortGrid > div")].filter(c => c.style.display !== "none" && c.textContent.includes("OPEN"));
      for (const c of visible) {
        const p = c.textContent.match(/\d{4}/)?.[0];
        if (p) await window.pullBackPort(p, false);
      }
    };
  }
  setInterval(wirePortFilter, 2000); wirePortFilter();

  function upgradeRunAllCombo() {
    const btn = [...document.querySelectorAll("button, span, a")].find(e => e.textContent.trim().startsWith("RUN ALL") || e.textContent.trim().startsWith("LIVE ("));
    if (!btn || btn.dataset.combo) return;
    btn.dataset.combo = "1";
    btn.onclick = async (ev) => {
      ev.stopImmediatePropagation();
      btn.textContent = "PULLING+RUNNING...";
      try {
        await fetch("http://127.0.0.1:8170/api/pull-all", { cache: "no-store" }).catch(() => null);
        const d = await (await fetch("http://127.0.0.1:8170/api/run-all", { cache: "no-store" })).json();
        btn.textContent = `LIVE (${d.launched || 0})`;
      } catch (e) { btn.textContent = "RUN ALL"; }
    };
  }
  setInterval(upgradeRunAllCombo, 2000); upgradeRunAllCombo();
})();
