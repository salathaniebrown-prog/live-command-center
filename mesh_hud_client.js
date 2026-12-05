(function () {
  if (document.getElementById("alstra-hmac-hud")) return;
  const hud = document.createElement("div");
  hud.id = "alstra-hmac-hud";
  hud.style.cssText = "position:fixed;bottom:12px;right:12px;z-index:999999;background:#060c14;border:1px solid #00f5d4;border-radius:8px;padding:10px 14px;font-family:monospace;font-size:11px;color:#e0fbfc;max-width:340px;";
  hud.innerHTML = '<div style="display:flex;justify-content:space-between;margin-bottom:6px;"><b style="color:#00f5d4">ALSTRA MESH-30D</b><span id="mesh-badge" style="color:#ffd166">SYNC</span></div><div id="mesh-meta" style="margin-bottom:6px">Waiting...</div><div id="mesh-nodes" style="display:grid;grid-template-columns:1fr 1fr;gap:4px"></div>';
  document.body.appendChild(hud);

  const canon = (o) => {
    if (o === null || typeof o !== "object") return JSON.stringify(o);
    if (Array.isArray(o)) return "[" + o.map(canon).join(",") + "]";
    return "{" + Object.keys(o).filter(k => k !== "hmac_sig").sort().map(k => JSON.stringify(k) + ":" + canon(o[k])).join(",") + "}";
  };

  async function verify(raw, hexKey) {
    try {
      const d = JSON.parse(raw);
      if (!d.hmac_sig || !hexKey) return null;
      const enc = new TextEncoder();
      const k = await crypto.subtle.importKey("raw", enc.encode(hexKey), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
      const sig = await crypto.subtle.sign("HMAC", k, enc.encode(canon(d)));
      const hex = Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, "0")).join("");
      return hex === d.hmac_sig ? d : null;
    } catch (e) { return null; }
  }

  async function boot() {
    let key = "";
    try { key = (await (await fetch("http://127.0.0")).json()).key || ""; } catch (e) {}
    const ws = new WebSocket("ws://127.0.0.1:8095");
    ws.onmessage = async (ev) => {
      const d = await verify(ev.data, key);
      const b = document.getElementById("mesh-badge");
      if (!d) { b.textContent = "REJECTED"; b.style.color = "#ff4d6d"; return; }
      b.textContent = "HMAC OK"; b.style.color = "#00f5d4";
      document.getElementById("mesh-meta").textContent = "Cycle #" + d.cycle + " | RAM: " + d.ram_pct + "% | " + d.mesh_hash.slice(0, 10);
      document.getElementById("mesh-nodes").innerHTML = Object.entries(d.nodes || {}).map(([n, s]) =>
        '<div style="background:#0d1b2a;padding:3px 5px;border-left:2px solid ' + (s === 200 ? "#00f5d4" : "#ff4d6d") + '">' + n + ": " + s + "</div>"
      ).join("");
    };
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", boot) : boot();
})();
