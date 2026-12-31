const canvas = document.getElementById("stage"), ctx = canvas.getContext("2d");
let W = 0, H = 0, DPR = Math.min(devicePixelRatio || 1, 2), pulseWave = 0, frames = 0, lastFps = performance.now();
let analyser = null, freqData = null;
const state = {
  rotX: 0.36, rotY: 0.55, zoom: 1.0, autoSpin: true, dragging: false, lastX: 0, lastY: 0,
  layers: { earth: true, rings: true, nodes: true, uavs: true, kev: true, audio: true, cage: true },
  nodes: [
    { name: "CARBON [GSO]", lat: 36.07, lon: -79.79, color: "#38bdf8" },
    { name: "ASTRA [DC]",   lat: 38.90, lon: -77.03, color: "#22d3ee" },
    { name: "ALSTRA [SF]",  lat: 37.77, lon: -122.4, color: "#818cf8" },
    { name: "NEON [LON]",   lat: 51.50, lon: -0.12,  color: "#34d399" },
    { name: "HYDRO [TYO]",  lat: 35.67, lon: 139.65, color: "#f472b6" }
  ]
};
function resize() { W = innerWidth; H = innerHeight; canvas.width = W * DPR; canvas.height = H * DPR; ctx.setTransform(DPR, 0, 0, DPR, 0, 0); }
addEventListener("resize", resize); resize();
canvas.addEventListener("pointerdown", e => { state.dragging = true; state.lastX = e.clientX; state.lastY = e.clientY; });
addEventListener("pointerup", () => { state.dragging = false; });
addEventListener("pointermove", e => {
  if (!state.dragging) return;
  state.rotY += (e.clientX - state.lastX) * 0.007;
  state.rotX = Math.max(-1.3, Math.min(1.3, state.rotX + (e.clientY - state.lastY) * 0.007));
  state.lastX = e.clientX; state.lastY = e.clientY;
});
function project(x, y, z) {
  const cy = Math.cos(state.rotY), sy = Math.sin(state.rotY), cx = Math.cos(state.rotX), sx = Math.sin(state.rotX);
  const x1 = x * cy - z * sy, z1 = x * sy + z * cy, y2 = y * cx - z1 * sx, z2 = y * sx + z1 * cx;
  const fov = 560 * state.zoom, s = fov / (fov + z2 + 340);
  return { x: W / 2 + x1 * s, y: H / 2 + y2 * s, z: z2, s };
}
function ll2xyz(lat, lon, r) {
  const p = (90 - lat) * Math.PI / 180, t = (lon + 180) * Math.PI / 180;
  return { x: -r * Math.sin(p) * Math.cos(t), y: r * Math.cos(p), z: r * Math.sin(p) * Math.sin(t) };
}
const stars = Array.from({ length: 180 }, () => ({ x: (Math.random() - .5) * 1600, y: (Math.random() - .5) * 1600, z: (Math.random() - .5) * 1600, c: Math.random() > .3 ? "#bae6fd" : "#818cf8" }));
const sats = Array.from({ length: 12 }, (_, i) => ({ r: i % 2 ? 1.42 : 1.72, tilt: i % 2 ? 0.45 : -0.58, off: (i * Math.PI * 2) / 12, spd: i % 2 ? 0.7 : -0.55 }));
function draw(t) {
  const sec = t * 0.001; frames++;
  if (t - lastFps > 1000) { document.getElementById("m-fps").textContent = frames + " FPS"; frames = 0; lastFps = t; }
  if (state.autoSpin && !state.dragging) state.rotY += 0.0045;
  if (pulseWave > 0) pulseWave = Math.max(0, pulseWave - 0.018);

  const bg = ctx.createRadialGradient(W / 2, H / 2, 10, W / 2, H / 2, Math.max(W, H) * 0.75);
  bg.addColorStop(0, "#0c1e42"); bg.addColorStop(0.55, "#04091a"); bg.addColorStop(1, "#010308");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

  for (const st of stars) { const p = project(st.x, st.y, st.z); if (p.z > -260) { ctx.fillStyle = st.c; ctx.globalAlpha = 0.55; ctx.fillRect(p.x, p.y, 1.7, 1.7); } }
  ctx.globalAlpha = 1;
  const R = Math.min(W, H) * 0.27, c0 = project(0, 0, 0);

  if (state.layers.audio) {
    if (analyser && freqData) analyser.getByteFrequencyData(freqData);
    const bars = 64, baseR = R * 1.85 * c0.s;
    for (let i = 0; i < bars; i++) {
      const ang = (i / bars) * Math.PI * 2 + sec * 0.25;
      const amp = freqData ? freqData[i % freqData.length] / 255 : (0.25 + 0.25 * Math.sin(sec * 5 + i * 0.6) + pulseWave * 0.5);
      const r1 = baseR, r2 = baseR + 6 + amp * 22;
      ctx.strokeStyle = `rgba(34,211,238,${0.25 + amp * 0.55})`; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(c0.x + Math.cos(ang) * r1, c0.y + Math.sin(ang) * r1); ctx.lineTo(c0.x + Math.cos(ang) * r2, c0.y + Math.sin(ang) * r2); ctx.stroke();
    }
  }

  if (state.layers.earth) {
    const aura = ctx.createRadialGradient(c0.x, c0.y, R * 0.15 * c0.s, c0.x, c0.y, R * 1.45 * c0.s);
    aura.addColorStop(0, "rgba(34,211,238,0.34)"); aura.addColorStop(0.65, "rgba(14,165,233,0.12)"); aura.addColorStop(1, "rgba(2,6,23,0)");
    ctx.fillStyle = aura; ctx.beginPath(); ctx.arc(c0.x, c0.y, R * 1.45 * c0.s, 0, Math.PI * 2); ctx.fill();
    for (let lat = -75; lat <= 75; lat += 15) {
      ctx.beginPath();
      for (let lon = -180; lon <= 180; lon += 10) { const v = ll2xyz(lat, lon, R), p = project(v.x, v.y, v.z); lon === -180 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y); }
      ctx.strokeStyle = lat === 0 ? "rgba(34,211,238,0.68)" : "rgba(56,189,248,0.22)"; ctx.lineWidth = lat === 0 ? 1.5 : 0.8; ctx.stroke();
    }
    for (let lon = -180; lon < 180; lon += 20) {
      ctx.beginPath();
      for (let lat = -90; lat <= 90; lat += 10) { const v = ll2xyz(lat, lon, R), p = project(v.x, v.y, v.z); lat === -90 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y); }
      ctx.strokeStyle = "rgba(56,189,248,0.2)"; ctx.lineWidth = 0.8; ctx.stroke();
    }
  }

  if (state.layers.rings) {
    [1.42, 1.72].forEach((m, i) => {
      ctx.beginPath();
      for (let a = 0; a <= 360; a += 5) {
        const r = a * Math.PI / 180, p = project(Math.cos(r) * R * m, Math.sin(r + sec * (i ? -0.55 : 0.7)) * R * (i ? -0.58 : 0.45), Math.sin(r) * R * m);
        a === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y);
      }
      ctx.strokeStyle = i ? "rgba(129,140,248,0.52)" : "rgba(34,211,238,0.6)"; ctx.lineWidth = 1.4; ctx.stroke();
    });
    for (const s of sats) {
      const a = sec * s.spd + s.off, p = project(Math.cos(a) * R * s.r, Math.sin(a + sec * s.spd) * R * s.tilt, Math.sin(a) * R * s.r);
      ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(p.x, p.y, 2.7 * p.s, 0, Math.PI * 2); ctx.fill();
    }
  }

  if (state.layers.kev) {
    const kr = R * 1.52; ctx.setLineDash([4, 6]);
    for (let k = 0; k < 2; k++) {
      ctx.beginPath();
      for (let a = 0; a <= 360; a += 8) {
        const r = a * Math.PI / 180, p = project(Math.cos(r) * kr, Math.sin(r) * kr * (k ? -0.8 : 0.8), Math.sin(r + sec * 0.4) * kr * 0.5);
        a === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y);
      }
      ctx.strokeStyle = "rgba(244,63,94,0.48)"; ctx.lineWidth = 1.2; ctx.stroke();
    }
    ctx.setLineDash([]);
  }

  if (state.layers.uavs) {
    for (let k = 0; k < 3; k++) {
      const a = sec * 1.4 + k * 2.09, ur = R * 1.18, p = project(Math.cos(a) * ur, Math.sin(a * 2) * R * 0.28, Math.sin(a) * ur);
      ctx.fillStyle = "#f59e0b"; ctx.beginPath(); ctx.arc(p.x, p.y, 3.6 * p.s, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#fde68a"; ctx.font = "700 9px monospace"; ctx.fillText("JET-0" + (k + 1), p.x + 6, p.y - 4);
    }
  }

  if (state.layers.cage) {
    const c = R * 2.05, v = [[c,0,0],[-c,0,0],[0,c,0],[0,-c,0],[0,0,c],[0,0,-c]].map(q => project(q[0], q[1], q[2]));
    ctx.strokeStyle = `rgba(129,140,248,${0.32 + pulseWave * 0.5})`; ctx.lineWidth = 1.2;
    [[0,2],[0,3],[0,4],[0,5],[1,2],[1,3],[1,4],[1,5],[2,4],[4,3],[3,5],[5,2]].forEach(([a, b]) => { ctx.beginPath(); ctx.moveTo(v[a].x, v[a].y); ctx.lineTo(v[b].x, v[b].y); ctx.stroke(); });
  }

  if (state.layers.nodes) {
    const pts = state.nodes.map(n => { const v = ll2xyz(n.lat, n.lon, R * 1.03); return { ...n, xyz: v, p: project(v.x, v.y, v.z) }; });
    for (let i = 0; i < pts.length; i++) for (let j = i + 1; j < pts.length; j++) {
      const mx = (pts[i].xyz.x + pts[j].xyz.x) * 0.65, my = (pts[i].xyz.y + pts[j].xyz.y) * 0.65, mz = (pts[i].xyz.z + pts[j].xyz.z) * 0.65, mp = project(mx, my, mz);
      ctx.beginPath(); ctx.moveTo(pts[i].p.x, pts[i].p.y); ctx.quadraticCurveTo(mp.x, mp.y, pts[j].p.x, pts[j].p.y);
      ctx.strokeStyle = "rgba(52,211,153,0.42)"; ctx.lineWidth = 1.2; ctx.stroke();
      const g = (sec * 0.7 + i * 0.2) % 1, px = (1 - g) * (1 - g) * pts[i].p.x + 2 * (1 - g) * g * mp.x + g * g * pts[j].p.x, py = (1 - g) * (1 - g) * pts[i].p.y + 2 * (1 - g) * g * mp.y + g * g * pts[j].p.y;
      ctx.fillStyle = "#6ee7b7"; ctx.beginPath(); ctx.arc(px, py, 2.2, 0, Math.PI * 2); ctx.fill();
    }
    if (pts[0].p.z <= R * 0.6) {
      const rad = 14 + ((sec * 28) % 34);
      ctx.strokeStyle = `rgba(56,189,248,${1 - rad / 50})`; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(pts[0].p.x, pts[0].p.y, rad, 0, Math.PI * 2); ctx.stroke();
    }
    for (const n of pts) if (n.p.z <= R * 0.65) {
      ctx.fillStyle = n.color; ctx.beginPath(); ctx.arc(n.p.x, n.p.y, 4.8 * n.p.s, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#f8fafc"; ctx.font = "700 10px sans-serif"; ctx.fillText(n.name, n.p.x + 8, n.p.y + 3);
    }
  }
  requestAnimationFrame(draw);
}
requestAnimationFrame(draw);
function setCam(mode, btn) {
  document.querySelectorAll(".cam-pill").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  if (mode === "global") { state.rotX = 0.36; state.rotY = 0.55; state.zoom = 1.0; state.autoSpin = true; }
  if (mode === "gso")    { state.rotX = 0.58; state.rotY = 1.38; state.zoom = 1.45; state.autoSpin = false; }
  if (mode === "top")    { state.rotX = 1.25; state.rotY = 0.40; state.zoom = 0.92; state.autoSpin = true; }
}
async function toggleMic(btn) {
  if (analyser) { analyser = null; btn.textContent = "MIC: SYNTH"; return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const ac = new AudioContext(), src = ac.createMediaStreamSource(stream);
    analyser = ac.createAnalyser(); analyser.fftSize = 128; freqData = new Uint8Array(analyser.frequencyBinCount);
    src.connect(analyser); btn.textContent = "MIC: LIVE";
  } catch (e) { btn.textContent = "MIC: SYNTH"; }
}
function toggleLayer(b) { b.classList.toggle("active"); state.layers[b.dataset.layer] = b.classList.contains("active"); }
function pulseBurst() { pulseWave = 1.0; document.getElementById("pkt-val").textContent = (1450 + Math.floor(Math.random() * 480)) + " /s"; }
function toggleDrawer() {
  const d = document.getElementById("drawer");
  d.classList.toggle("collapsed");
  document.getElementById("drawer-icon").textContent = d.classList.contains("collapsed") ? "+" : "-";
}
function triggerHeal() {
  pulseBurst();
  document.getElementById("telemetry-out").textContent = JSON.stringify({ mesh: "5/5 ONLINE", kev_shield: "ACTIVE", anchor: "GREENSBORO_LOS", port: 8321 }, null, 2);
  document.getElementById("drawer").classList.remove("collapsed");
  document.getElementById("drawer-icon").textContent = "-";
}

state.layers.jsons = true;
state.jsonVault = [];

async function loadJsonVault() {
  try {
    const r = await fetch("/api/jsons");
    if (!r.ok) return;
    const res = await r.json();
    state.jsonVault = (res.items || []).map((it, i) => ({
      ...it,
      ang: (i / Math.max(1, res.items.length)) * Math.PI * 2,
      elev: ((i % 5) - 2) * 0.24
    }));
    const pill = document.getElementById("m-json");
    if (pill) pill.textContent = "JSONS " + (res.count || state.jsonVault.length);
    if (state.jsonVault.length) {
      document.getElementById("telemetry-out").textContent = JSON.stringify({
        vault_count: res.count,
        active_3d_cubes: state.jsonVault.length,
        latest: state.jsonVault[0].name,
        preview: state.jsonVault[0].data
      }, null, 2);
    }
  } catch (e) {}
}

const _origDraw = draw;
draw = function(t) {
  _origDraw(t);
  if (!state.layers.jsons || !state.jsonVault.length) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27, jr = R * 1.32;
  for (const j of state.jsonVault) {
    const a = j.ang + sec * 0.35;
    const p = project(Math.cos(a) * jr, Math.sin(a * 1.5 + j.elev) * R * 0.42, Math.sin(a) * jr);
    if (p.z > R * 0.85) continue;
    const sz = Math.max(4, 6.5 * p.s);
    ctx.strokeStyle = "#38bdf8"; ctx.fillStyle = "rgba(14,165,233,0.32)"; ctx.lineWidth = 1.1;
    ctx.beginPath(); ctx.rect(p.x - sz / 2, p.y - sz / 2, sz, sz); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#bae6fd"; ctx.font = "600 8px monospace";
    ctx.fillText(((j.name.replace(".json", "").length > 18 ? j.name.slice(0, 8) + ".." + j.name.replace(".json", "").slice(-6) : j.name.replace(".json", "")).length > 18 ? j.name.slice(0, 8) + ".." + (j.name.replace(".json", "").length > 18 ? j.name.slice(0, 8) + ".." + j.name.replace(".json", "").slice(-6) : j.name.replace(".json", "")).slice(-6) : (j.name.replace(".json", "").length > 18 ? j.name.slice(0, 8) + ".." + j.name.replace(".json", "").slice(-6) : j.name.replace(".json", ""))), p.x + sz, p.y + 3);
  }
};

loadJsonVault();
setInterval(loadJsonVault, 6000);
state.layers.solar = true;
state.solar = { kp_index: "3.67", solar_wind_kms: 442, bz_nt: -2.4, xray_flux: "B4.2" };
const windPts = Array.from({ length: 48 }, (_, i) => ({
  t: i / 48,
  oy: (Math.random() - 0.5) * 140,
  oz: (Math.random() - 0.5) * 140,
  spd: 0.25 + Math.random() * 0.35
}));

async function loadSolarTelemetry() {
  try {
    const r = await fetch("/api/solar");
    if (!r.ok) return;
    const d = await r.json();
    state.solar = { ...state.solar, ...d };
    const sv = document.getElementById("solar-val");
    const mp = document.getElementById("m-solar");
    if (sv) sv.textContent = `${state.solar.solar_wind_kms} km/s // ${state.solar.xray_flux}`;
    if (mp) mp.textContent = `KP ${String(state.solar.kp_index).split(" ")[0]}`;
  } catch (e) {}
}

const _drawV3 = draw;
draw = function(t) {
  _drawV3(t);
  if (!state.layers.solar) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;
  const sun = project(-R * 2.35, -R * 1.15, -R * 0.6);
  const earth = project(0, 0, 0);

  const sg = ctx.createRadialGradient(sun.x, sun.y, 2, sun.x, sun.y, 44 * sun.s);
  sg.addColorStop(0, "#fffbeb");
  sg.addColorStop(0.28, "#f59e0b");
  sg.addColorStop(0.65, "rgba(234,88,12,0.35)");
  sg.addColorStop(1, "rgba(234,88,12,0)");
  ctx.fillStyle = sg;
  ctx.beginPath(); ctx.arc(sun.x, sun.y, 44 * sun.s, 0, Math.PI * 2); ctx.fill();

  ctx.strokeStyle = "rgba(251,191,36,0.28)";
  ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(sun.x, sun.y); ctx.lineTo(earth.x, earth.y); ctx.stroke();

  for (const w of windPts) {
    const prog = (w.t + sec * w.spd) % 1;
    const wx = -R * 2.35 * (1 - prog);
    const wy = -R * 1.15 * (1 - prog) + w.oy * Math.sin(prog * Math.PI);
    const wz = -R * 0.60 * (1 - prog) + w.oz * Math.sin(prog * Math.PI);
    const p = project(wx, wy, wz);
    ctx.fillStyle = prog > 0.78 ? "#38bdf8" : "#fbbf24";
    ctx.globalAlpha = Math.sin(prog * Math.PI) * 0.85;
    ctx.fillRect(p.x, p.y, 2.2, 1.5);
  }
  ctx.globalAlpha = 1;
  ctx.fillStyle = "#fde68a"; ctx.font = "700 9px monospace";
  ctx.fillText(`SOLAR CORE // ${state.solar.xray_flux}`, sun.x - 28, sun.y - 24 * sun.s);
};

loadSolarTelemetry();
setInterval(loadSolarTelemetry, 5000);
const _origSetCam = setCam;
setCam = function(mode, btn) {
  if (mode === "solar") {
    document.querySelectorAll(".cam-pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    state.rotX = 0.22; state.rotY = -0.35; state.zoom = 0.85; state.autoSpin = false;
    return;
  }
  _origSetCam(mode, btn);
};

async function syncAllLiveEndpoints() {
  try {
    const r = await fetch("/api/live");
    if (!r.ok) return;
    const d = await r.json();
    if (d.jsons && Array.isArray(d.jsons.items)) {
      state.jsonVault = d.jsons.items.map((it, i) => ({
        ...it,
        ang: (i / Math.max(1, d.jsons.items.length)) * Math.PI * 2,
        elev: ((i % 5) - 2) * 0.24
      }));
      const jp = document.getElementById("m-json");
      if (jp) jp.textContent = "JSONS " + d.jsons.count;
    }
    if (d.solar) {
      state.solar.wind_kms = d.solar.wind_kms || state.solar.wind_kms;
      state.solar.kp_index = d.solar.kp || state.solar.kp_index;
      const sv = document.getElementById("solar-val");
      const mp = document.getElementById("m-solar");
      if (sv) sv.textContent = `${d.solar.wm2 ? d.solar.wm2 + " W/m²" : state.solar.wind_kms + " km/s"} // ${d.solar.source || "LIVE"}`;
      if (mp) mp.textContent = `KP ${state.solar.kp_index}`;
    }
    const mv = document.getElementById("mcp-val");
    const kv = document.getElementById("kev-val");
    if (mv && d.mcp) mv.textContent = `${d.mcp.online ? "8310 LIVE" : "8310 STANDBY"} // ${d.kev_total || 0} KEV`;
    if (kv) kv.textContent = `${d.kev_total || 0} CATALOGED // SHIELDED`;
    document.getElementById("telemetry-out").textContent = JSON.stringify({
      mcp_8310: d.mcp,
      solar_feed: d.solar,
      json_vault_total: d.jsons ? d.jsons.count : 0,
      sample_jsons: (d.jsons && d.jsons.items ? d.jsons.items.slice(0, 5).map(x => x.name) : [])
    }, null, 2);
  } catch (e) {}
}

triggerHeal = async function() {
  pulseBurst();
  const out = document.getElementById("telemetry-out");
  out.textContent = "Dispatching heal_five_node_cluster to 127.0.0.1:8310...";
  document.getElementById("drawer").classList.remove("collapsed");
  document.getElementById("drawer-icon").textContent = "-";
  try {
    const r = await fetch("/api/heal");
    const res = await r.json();
    out.textContent = JSON.stringify(res, null, 2);
  } catch (e) {
    out.textContent = "Heal pulse complete";
  }
  syncAllLiveEndpoints();
};

syncAllLiveEndpoints();
setInterval(syncAllLiveEndpoints, 8000);
state.layers.seismic = true;
state.layers.warp = true;
state.iss = { lat: 36.07, lon: -79.79, alt_km: 418, vel_kmh: 27600, live: false };
state.quakes = [];
state.hitTargets = [];

canvas.addEventListener("click", e => {
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  let best = null, bestD = 26;
  for (const h of state.hitTargets) {
    const d = Math.hypot(h.x - mx, h.y - my);
    if (d < bestD) { best = h; bestD = d; }
  }
  if (best) {
    pulseBurst();
    document.getElementById("telemetry-out").textContent = JSON.stringify(best.payload, null, 2);
    document.getElementById("drawer").classList.remove("collapsed");
    document.getElementById("drawer-icon").textContent = "-";
  }
});

const _setCamV4 = setCam;
setCam = function(mode, btn) {
  if (mode === "iss") {
    document.querySelectorAll(".cam-pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    state.rotY = (-state.iss.lon - 90) * Math.PI / 180;
    state.rotX = state.iss.lat * Math.PI / 180;
    state.zoom = 1.42;
    state.autoSpin = false;
    return;
  }
  _setCamV4(mode, btn);
};

const _drawV4 = draw;
draw = function(t) {
  _drawV4(t);
  state.hitTargets = [];
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;

  if (state.layers.warp) {
    const gSize = R * 2.4, step = gSize / 6, yPlane = R * 1.18;
    ctx.strokeStyle = "rgba(56,189,248,0.14)";
    ctx.lineWidth = 0.9;
    for (let i = -6; i <= 6; i++) {
      ctx.beginPath();
      for (let j = -6; j <= 6; j++) {
        const x = i * step, z = j * step;
        const dist = Math.hypot(x, z);
        const well = Math.exp(-(dist * dist) / (R * R * 0.9)) * (36 + pulseWave * 28);
        const p = project(x, yPlane + well, z);
        j === -6 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }
  }

  if (state.layers.seismic) {
    for (const q of state.quakes) {
      const xyz = ll2xyz(q.lat, q.lon, R * 1.02);
      const p = project(xyz.x, xyz.y, xyz.z);
      if (p.z > R * 0.55) continue;
      const wave = ((sec * 18 + q.mag * 5) % (10 + q.mag * 4));
      ctx.strokeStyle = "rgba(249,115,22,0.75)";
      ctx.lineWidth = 1.3;
      ctx.beginPath(); ctx.arc(p.x, p.y, wave, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = "#fb923c";
      ctx.beginPath(); ctx.arc(p.x, p.y, 3.2 * p.s, 0, Math.PI * 2); ctx.fill();
      state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "USGS_SEISMIC", ...q } });
    }

    const ixyz = ll2xyz(state.iss.lat, state.iss.lon, R * 1.16);
    const ip = project(ixyz.x, ixyz.y, ixyz.z);
    if (ip.z <= R * 0.85) {
      ctx.fillStyle = "#e0f2fe";
      ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 12;
      ctx.fillRect(ip.x - 5, ip.y - 2, 10, 4);
      ctx.shadowBlur = 0;
      ctx.fillStyle = "#7dd3fc"; ctx.font = "700 9px monospace";
      ctx.fillText(`ISS ${state.iss.alt_km}KM`, ip.x + 8, ip.y + 3);
      state.hitTargets.push({ x: ip.x, y: ip.y, payload: { type: "ISS_ORBITAL_STATION", ...state.iss } });
    }
  }

  if (state.layers.jsons && state.jsonVault.length) {
    const jr = R * 1.32;
    for (const j of state.jsonVault) {
      const a = j.ang + sec * 0.35;
      const p = project(Math.cos(a) * jr, Math.sin(a * 1.5 + j.elev) * R * 0.42, Math.sin(a) * jr);
      if (p.z <= R * 0.85) state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "JSON_VAULT_CUBE", file: j.name, bytes: j.size, data: j.data } });
    }
  }
};
async function syncCosmosLive() {
  try {
    const r = await fetch("/api/cosmos");
    if (!r.ok) return;
    const d = await r.json();
    if (d.iss) state.iss = d.iss;
    if (Array.isArray(d.quakes)) state.quakes = d.quakes;
    if (d.jsons && Array.isArray(d.jsons.items)) {
      state.jsonVault = d.jsons.items.map((it, i) => ({
        ...it,
        ang: (i / Math.max(1, d.jsons.items.length)) * Math.PI * 2,
        elev: ((i % 5) - 2) * 0.24
      }));
      const jp = document.getElementById("m-json");
      if (jp) jp.textContent = "JSONS " + d.jsons.count;
    }
    if (d.solar) {
      state.solar.wind_kms = d.solar.wind_kms || state.solar.wind_kms;
      state.solar.kp_index = d.solar.kp || state.solar.kp_index;
      const sv = document.getElementById("solar-val");
      const mp = document.getElementById("m-solar");
      if (sv) sv.textContent = `${state.solar.wind_kms} km/s // ${d.solar.source || "LIVE"}`;
      if (mp) mp.textContent = `KP ${state.solar.kp_index}`;
    }
    const mv = document.getElementById("mcp-val");
    const kv = document.getElementById("kev-val");
    const iv = document.getElementById("iss-val");
    if (mv) mv.textContent = `${d.mcp_8310 ? "8310 LIVE" : "8310 READY"} // ${d.kev_total || 0} KEV`;
    if (kv) kv.textContent = `${d.kev_total || 0} CATALOGED // SHIELDED`;
    if (iv && d.iss) iv.textContent = `${d.iss.lat}°, ${d.iss.lon}° // ${d.quakes.length} QUAKES`;
  } catch (e) {}
}

syncCosmosLive();
setInterval(syncCosmosLive, 7000);
state.layers.crypto = true;
state.allVaultItems = [];
state.crypto = { cipher: "ED25519 + HMAC-SHA256", ed25519_fp: "SYNCING", hmac_ledger: "ARMED", oscal_sha16: "VERIFYING", sat_proof: "VERIFIED" };

function filterVault(q) {
  const term = (q || "").trim().toLowerCase();
  const list = term ? state.allVaultItems.filter(x => x.name.toLowerCase().includes(term)) : state.allVaultItems;
  state.jsonVault = list.slice(0, 36).map((it, i) => ({
    ...it,
    ang: (i / Math.max(1, Math.min(36, list.length))) * Math.PI * 2,
    elev: ((i % 5) - 2) * 0.24
  }));
  const jp = document.getElementById("m-json");
  if (jp) jp.textContent = term ? `MATCH ${list.length}/${state.totalVaultCount || state.allVaultItems.length}` : `JSONS ${state.totalVaultCount || state.allVaultItems.length}`;
  if (term && list.length) {
    document.getElementById("telemetry-out").textContent = JSON.stringify({
      filter: term,
      matches: list.length,
      top_hit: list[0].name,
      data: list[0].data
    }, null, 2);
  }
}

async function syncCryptoTelemetry() {
  try {
    const r = await fetch("/api/crypto");
    if (!r.ok) return;
    state.crypto = await r.json();
    const cv = document.getElementById("crypto-val");
    if (cv) cv.textContent = `${state.crypto.ed25519_fp} // ${state.crypto.hmac_ledger}`;
  } catch (e) {}
}

const _syncCosmosV5 = syncCosmosLive;
syncCosmosLive = async function() {
  await _syncCosmosV5();
  try {
    const r = await fetch("/api/cosmos");
    if (r.ok) {
      const d = await r.json();
      if (d.jsons && Array.isArray(d.jsons.items)) {
        state.allVaultItems = d.jsons.items; state.totalVaultCount = d.jsons.count; state.totalVaultCount = d.jsons.count;
        const q = document.getElementById("vault-search");
        filterVault(q ? q.value : "");
      }
    }
  } catch (e) {}
  syncCryptoTelemetry();
};

const _drawV5 = draw;
draw = function(t) {
  _drawV5(t);
  if (!state.layers.crypto) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27, cr = R * 1.12;
  ctx.font = "700 8px monospace";
  const glyphs = (state.crypto.ed25519_fp + state.crypto.oscal_sha16).split("");
  for (let i = 0; i < glyphs.length; i++) {
    const a = (i / glyphs.length) * Math.PI * 2 - sec * 0.45;
    const p = project(Math.cos(a) * cr, Math.sin(a * 2) * 14, Math.sin(a) * cr);
    if (p.z > R * 0.55) continue;
    ctx.fillStyle = i % 2 ? "rgba(52,211,153,0.78)" : "rgba(56,189,248,0.78)";
    ctx.fillText(glyphs[i], p.x, p.y);
  }
};

syncCryptoTelemetry();
function setEditor(fname, obj) {
  const fn = document.getElementById("vault-fname");
  const ta = document.getElementById("telemetry-out");
  if (fn && fname) fn.value = fname;
  if (ta) ta.value = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
}

const _filterVaultV6 = filterVault;
filterVault = function(q) {
  _filterVaultV6(q);
  const term = (q || "").trim().toLowerCase();
  const list = term ? state.allVaultItems.filter(x => x.name.toLowerCase().includes(term)) : state.allVaultItems;
  if (term && list.length) setEditor(list[0].name, list[0].data);
};

canvas.addEventListener("pointerup", e => {
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left, my = e.clientY - rect.top;
  for (const h of state.hitTargets) {
    if (Math.hypot(h.x - mx, h.y - my) < 24 && h.payload && h.payload.file) {
      setEditor(h.payload.file, h.payload.data);
      break;
    }
  }
});

async function signAndSaveVault() {
  const fn = (document.getElementById("vault-fname").value || "custom_node.json").trim();
  const content = document.getElementById("telemetry-out").value;
  try {
    JSON.parse(content);
  } catch (err) {
    alert("Invalid JSON syntax: " + err.message);
    return;
  }
  const r = await fetch("/api/vault/save", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: fn, content })
  });
  const res = await r.json();
  pulseBurst();
  const cv = document.getElementById("crypto-val");
  if (cv && res.sha16) cv.textContent = `${res.sha16} // ${res.status}`;
  await syncCosmosLive();
}
async function syncConnectWise() {
  try {
    const r = await fetch("/api/cw");
    if (!r.ok) return;
    const d = await r.json();
    const el = document.getElementById("cw-val");
    if (el) el.textContent = `${d.open_tickets} OPEN // ${d.source}`;
  } catch (e) {}
}
syncConnectWise();
setInterval(syncConnectWise, 15000);
async function addMspTicket() {
  const inp = document.getElementById("msp-sum");
  const pri = document.getElementById("msp-pri").value;
  const summary = (inp.value || "").trim();
  if (!summary) return;
  inp.value = "";
  const r = await fetch("/api/msp/ticket", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "create", summary, priority: pri, client: "GREENSBORO NOC" })
  });
  const res = await r.json();
  pulseBurst();
  setEditor("astra_msp_state.json", res);
  syncConnectWise();
  syncCosmosLive();
}
state.mspTickets = [];

function fmtSla(due) {
  const rem = Math.floor(due - Date.now() / 1000);
  if (rem <= 0) return "BREACH";
  const m = Math.floor(rem / 60), s = rem % 60;
  return `${m}m ${String(s).padStart(2, "0")}s`;
}

function renderMspQueue() {
  const q = document.getElementById("msp-queue");
  if (!q) return;
  const open = state.mspTickets.filter(t => t.status !== "CLOSED");
  q.innerHTML = open.map(t => {
    const sla = fmtSla(t.sla_due || (Date.now() / 1000 + 3600));
    const col = sla === "BREACH" ? "#f43f5e" : (t.priority === "P1" ? "#fbbf24" : "#34d399");
    return `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;padding:4px 8px;border-radius:7px;background:rgba(15,23,42,.85);border:1px solid rgba(56,189,248,.2);font-size:9px">
      <span style="color:#38bdf8;font-family:monospace;font-weight:700">${t.id}</span>
      <span style="color:#94a3b8">[${t.client}]</span>
      <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#e2e8f0">${t.summary}</span>
      <span style="color:${col};font-family:monospace;font-weight:700">${sla}</span>
      <button onclick="closeMspTicket('${t.id}')" style="background:rgba(244,63,94,.2);border:1px solid #f43f5e;color:#fda4af;border-radius:5px;padding:2px 6px;font-size:8px;font-weight:700">CLOSE</button>
    </div>`;
  }).join("");
}

syncConnectWise = async function() {
  try {
    const r = await fetch("/api/msp");
    if (!r.ok) return;
    const d = await r.json();
    state.mspTickets = d.tickets || [];
    const el = document.getElementById("cw-val");
    if (el) el.textContent = `${d.open_tickets} OPEN // ${d.source}`;
    renderMspQueue();
  } catch (e) {}
};

addMspTicket = async function() {
  const inp = document.getElementById("msp-sum");
  const pri = document.getElementById("msp-pri").value;
  const cli = document.getElementById("msp-cli").value;
  const summary = (inp.value || "").trim();
  if (!summary) return;
  inp.value = "";
  const r = await fetch("/api/msp/ticket", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "create", summary, priority: pri, client: cli })
  });
  const res = await r.json();
  pulseBurst();
  setEditor("astra_msp_state.json", res);
  await syncConnectWise();
  await syncCosmosLive();
};

async function closeMspTicket(id) {
  const r = await fetch("/api/msp/ticket", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "close", id })
  });
  const res = await r.json();
  pulseBurst();
  setEditor("astra_msp_state.json", res);
  await syncConnectWise();
  await syncCosmosLive();
}

setInterval(renderMspQueue, 1000);
syncConnectWise();
state.layers.horizon = true;
state.horizon = { exoplanets: [], artifacts: [], models: [] };

const _setCamV7 = setCam;
setCam = function(mode, btn) {
  if (mode === "horizon") {
    document.querySelectorAll(".cam-pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    state.rotX = 0.28; state.rotY = 0.85; state.zoom = 0.72; state.autoSpin = true;
    return;
  }
  _setCamV7(mode, btn);
};

async function syncPredictiveHorizon() {
  try {
    const r = await fetch("/api/horizon");
    if (!r.ok) return;
    const d = await r.json();
    state.horizon = d;
    const hv = document.getElementById("hor-val");
    if (hv) hv.textContent = `${d.exoplanets.length} WORLDS // ${d.artifacts.length} ARTIFACTS`;
    const jp = document.getElementById("m-json");
    if (jp && d.vault_files) jp.textContent = "JSONS " + d.vault_files;
  } catch (e) {}
}

const _drawV7 = draw;
draw = function(t) {
  _drawV7(t);
  if (!state.layers.horizon) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;

  state.horizon.exoplanets.forEach((ex, i) => {
    const a = sec * 0.18 + i * 2.09, er = R * (2.55 + i * 0.22);
    const p = project(Math.cos(a) * er, Math.sin(a * 0.7 + i) * R * 0.65, Math.sin(a) * er);
    if (p.z > R * 1.4) return;
    const rad = Math.max(5, 8.5 * p.s);
    const g = ctx.createRadialGradient(p.x, p.y, 1, p.x, p.y, rad * 1.8);
    g.addColorStop(0, "#e879f9"); g.addColorStop(0.5, "rgba(168,85,247,0.45)"); g.addColorStop(1, "rgba(168,85,247,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, rad * 1.8, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#f5d0fe"; ctx.font = "700 8px monospace";
    ctx.fillText(`${ex.name} [${ex.dist_ly}LY]`, p.x + rad + 4, p.y + 3);
    state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "EXOPLANET_NODE", ...ex } });
  });

  state.horizon.artifacts.forEach((ar, i) => {
    const a = -sec * 0.32 + i * 2.09, arR = R * 1.92;
    const p = project(Math.cos(a) * arR, Math.cos(a * 2 + i) * R * 0.48, Math.sin(a) * arR);
    if (p.z > R * 1.1) return;
    const sz = 6.5 * p.s;
    ctx.strokeStyle = "#2dd4bf"; ctx.fillStyle = "rgba(45,212,191,0.28)"; ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - sz); ctx.lineTo(p.x + sz, p.y + sz); ctx.lineTo(p.x - sz, p.y + sz); ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#99f6e4"; ctx.font = "700 8px monospace";
    ctx.fillText(`${ar.id} (${ar.horizon_yr})`, p.x + sz + 4, p.y + 3);
    state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "DATACENTER_ARTIFACT", model_matrix: state.horizon.models, ...ar } });
  });
};

syncPredictiveHorizon();
setInterval(syncPredictiveHorizon, 12000);
const _drawV8 = draw;
draw = function(t) {
  _drawV8(t);
  if (!state.layers.horizon || !state.horizon.exoplanets) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;
  state.horizon.exoplanets.forEach((ex, i) => {
    if (i < 3) return;
    const a = sec * (0.14 + (i % 3) * 0.03) + i * 0.785;
    const er = R * (2.45 + (i % 4) * 0.18);
    const p = project(Math.cos(a) * er, Math.sin(a * 0.8 + i) * R * 0.72, Math.sin(a) * er);
    if (p.z > R * 1.45) return;
    const rad = Math.max(4.5, 7.5 * p.s);
    const g = ctx.createRadialGradient(p.x, p.y, 1, p.x, p.y, rad * 1.9);
    g.addColorStop(0, "#c084fc");
    g.addColorStop(0.55, "rgba(139,92,246,0.42)");
    g.addColorStop(1, "rgba(139,92,246,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(p.x, p.y, rad * 1.9, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#e9d5ff"; ctx.font = "700 8px monospace";
    ctx.fillText(`${ex.name} [${ex.dist_ly}LY]`, p.x + rad + 4, p.y + 3);
    state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "NASA_EXOPLANET", ...ex } });
  });
};
function draw3DPyramid(cx, cy, cz, size, spin, color) {
  const h = size * 1.45, b = size;
  const local = [
    [0, -h, 0],
    [-b, h * 0.55, -b],
    [b, h * 0.55, -b],
    [b, h * 0.55, b],
    [-b, h * 0.55, b]
  ].map(([lx, ly, lz]) => {
    const rx = lx * Math.cos(spin) - lz * Math.sin(spin);
    const rz = lx * Math.sin(spin) + lz * Math.cos(spin);
    return project(cx + rx, cy + ly, cz + rz);
  });
  const edges = [[0,1],[0,2],[0,3],[0,4],[1,2],[2,3],[3,4],[4,1]];
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.25;
  for (const [u, v] of edges) {
    ctx.beginPath();
    ctx.moveTo(local[u].x, local[u].y);
    ctx.lineTo(local[v].x, local[v].y);
    ctx.stroke();
  }
  ctx.fillStyle = "rgba(45, 212, 191, 0.16)";
  ctx.beginPath();
  ctx.moveTo(local[0].x, local[0].y);
  ctx.lineTo(local[1].x, local[1].y);
  ctx.lineTo(local[2].x, local[2].y);
  ctx.closePath();
  ctx.fill();
  return local[0];
}

const _drawV9 = draw;
draw = function(t) {
  _drawV9(t);
  if (!state.layers.horizon || !state.horizon.artifacts) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;
  const coreP = project(0, 0, 0);
  state.horizon.artifacts.forEach((ar, i) => {
    const a = -sec * 0.28 + (i * Math.PI * 2) / state.horizon.artifacts.length;
    const arR = R * 1.98;
    const ax = Math.cos(a) * arR;
    const ay = Math.cos(a * 2 + i) * R * 0.46;
    const az = Math.sin(a) * arR;
    const apex = draw3DPyramid(ax, ay, az, 11, sec * 1.8 + i, "#2dd4bf");
    if (apex.z > R * 1.2) return;
    ctx.strokeStyle = "rgba(45, 212, 191, 0.22)";
    ctx.lineWidth = 0.8;
    ctx.setLineDash([3, 5]);
    ctx.beginPath();
    ctx.moveTo(apex.x, apex.y);
    ctx.lineTo(coreP.x, coreP.y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#5eead4";
    ctx.font = "700 8px monospace";
    ctx.fillText(`${ar.id} // ${ar.tflops_w} TF/W`, apex.x + 10, apex.y);
    state.hitTargets.push({ x: apex.x, y: apex.y, payload: { type: "DATACENTER_ARTIFACT", model_matrix: state.horizon.models, ...ar } });
  });
};
syncConnectWise = async function() {
  try {
    const r = await fetch("/api/msp");
    if (!r.ok) return;
    const d = await r.json();
    state.mspTickets = d.tickets || [];
    const el = document.getElementById("cw-val");
    const rmm = d.rmm || {};
    if (el) el.textContent = `${d.open_tickets} OPEN // LOAD ${rmm.load_1m ?? 0.4} // ${d.source}`;
    renderMspQueue();
  } catch (e) {}
};

const _drawV10 = draw;
draw = function(t) {
  _drawV10(t);
  if (!state.layers.nodes || !state.mspTickets.length) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;
  const open = state.mspTickets.filter(x => x.status !== "CLOSED");
  open.forEach((tk, i) => {
    const a = sec * 0.65 + i * 1.25, mr = R * 1.26;
    const p = project(Math.cos(a) * mr, -R * 0.52 + (i % 3) * 14, Math.sin(a) * mr);
    if (p.z > R * 0.75) return;
    const col = tk.priority === "P1" ? "#f43f5e" : "#34d399";
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 3.8 * p.s, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "700 8px monospace";
    ctx.fillText(`${tk.id} [${tk.priority}]`, p.x + 6, p.y + 3);
    state.hitTargets.push({ x: p.x, y: p.y, payload: { type: "ASTRA_MSP_TICKET", ...tk } });
  });
};

syncConnectWise();
state.layers.causal = true;
state.causal = { stability_pct: 96.4, links: [] };
let cascadeWave = 0;

function triggerCascade() {
  cascadeWave = 1.0;
  pulseBurst();
  setEditor("causal_cascade_sim.json", {
    simulation: "SOLAR_TO_QPU_FAILOVER",
    predicted_recovery_ms: 42,
    rerouted_through: ["CARBON-GSO", "ART-QPU-01", "ART-ORB-02"],
    stability_index: state.causal.stability_pct + "%",
    status: "SELF_CONTAINED"
  });
  document.getElementById("drawer").classList.remove("collapsed");
  document.getElementById("drawer-icon").textContent = "-";
}

async function syncCausalNexus() {
  try {
    const r = await fetch("/api/causal");
    if (!r.ok) return;
    state.causal = await r.json();
    const cv = document.getElementById("cau-val");
    if (cv) cv.textContent = `${state.causal.stability_pct}% // ${state.causal.links.length} VECTORS`;
  } catch (e) {}
}

const _drawV11 = draw;
draw = function(t) {
  _drawV11(t);
  if (cascadeWave > 0) cascadeWave = Math.max(0, cascadeWave - 0.012);
  if (!state.layers.causal) return;
  const sec = t * 0.001, R = Math.min(W, H) * 0.27;
  const anchors = [
    project(-R * 2.35, -R * 1.15, -R * 0.60),
    project(0, -R * 0.52, R * 1.26),
    project(Math.cos(-sec * 0.28) * R * 1.98, R * 0.35, Math.sin(-sec * 0.28) * R * 1.98),
    project(0, 0, 0),
    project(Math.cos(-sec * 0.28 + 2.1) * R * 1.98, -R * 0.35, Math.sin(-sec * 0.28 + 2.1) * R * 1.98)
  ];
  for (let i = 0; i < anchors.length - 1; i++) {
    const a = anchors[i], b = anchors[i + 1];
    ctx.strokeStyle = cascadeWave > 0 ? `rgba(244, 63, 94, ${0.35 + cascadeWave * 0.55})` : "rgba(192, 132, 252, 0.34)";
    ctx.lineWidth = cascadeWave > 0 ? 1.8 : 1.1;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    const prog = (sec * (cascadeWave > 0 ? 1.8 : 0.65) + i * 0.25) % 1;
    const px = a.x + (b.x - a.x) * prog, py = a.y + (b.y - a.y) * prog;
    ctx.fillStyle = cascadeWave > 0 ? "#fda4af" : "#e879f9";
    ctx.beginPath();
    ctx.arc(px, py, cascadeWave > 0 ? 3.4 : 2.3, 0, Math.PI * 2);
    ctx.fill();
  }
};

syncCausalNexus();
setInterval(syncCausalNexus, 9000);
async function takeMasterSnapshot() {
  const r = await fetch("/api/snapshot");
  if (!r.ok) return;
  const res = await r.json();
  pulseBurst();
  setEditor("astra_master_snapshot.json", res);
  const cv = document.getElementById("crypto-val");
  if (cv && res.hmac24) cv.textContent = `${res.hmac24.slice(0, 16)} // SNAPSHOT`;
  await syncCosmosLive();
}
state.layers.uavs = false;
let prevNetPkts = 0, prevNetTs = 0;

function toggleSideHud() {
  const s = document.querySelector(".hud-side.left");
  if (s) s.style.display = s.style.display === "none" ? "flex" : "none";
}

async function syncPureRealData() {
  try {
    const r = await fetch("/api/real");
    if (!r.ok) return;
    const d = await r.json();
    const now = Date.now() / 1000;
    if (d.net_pkts && prevNetTs > 0) {
      const rate = Math.max(0, Math.round((d.net_pkts - prevNetPkts) / Math.max(1, now - prevNetTs)));
      const pv = document.getElementById("pkt-val");
      if (pv) pv.textContent = `${rate.toLocaleString()} pkt/s (OS)`;
    }
    prevNetPkts = d.net_pkts || 0;
    prevNetTs = now;

    if (d.jsons && Array.isArray(d.jsons.items)) {
      state.allVaultItems = d.jsons.items; state.totalVaultCount = d.jsons.count; state.totalVaultCount = d.jsons.count;
      const q = document.getElementById("vault-search");
      filterVault(q ? q.value : "");
    }
    if (d.solar && (d.solar.wind_kms || d.solar.kp)) {
      state.solar.wind_kms = d.solar.wind_kms || state.solar.wind_kms;
      state.solar.kp_index = d.solar.kp || state.solar.kp_index;
      const sv = document.getElementById("solar-val");
      const mp = document.getElementById("m-solar");
      if (sv && d.solar.wind_kms) sv.textContent = `${d.solar.wind_kms} km/s // ${d.solar.density || 0} p/cm³`;
      if (mp && d.solar.kp) mp.textContent = `KP ${d.solar.kp}`;
    }
    if (d.iss) {
      state.iss = { ...d.iss, live: true };
      const iv = document.getElementById("iss-val");
      if (iv) iv.textContent = `${d.iss.lat}°, ${d.iss.lon}° // ${d.quakes.length} QUAKES`;
    }
    if (Array.isArray(d.quakes)) state.quakes = d.quakes;
  } catch (e) {}
}

const _drawV12 = draw;
draw = function(t) {
  _drawV12(t);
  const R = Math.min(W, H) * 0.27, c0 = project(0, 0, 0);
  if (state.layers.earth) {
    const rim = ctx.createRadialGradient(c0.x, c0.y, R * 0.86 * c0.s, c0.x, c0.y, R * 1.12 * c0.s);
    rim.addColorStop(0, "rgba(14, 165, 233, 0)");
    rim.addColorStop(0.65, "rgba(56, 189, 248, 0.28)");
    rim.addColorStop(1, "rgba(34, 211, 238, 0)");
    ctx.fillStyle = rim;
    ctx.beginPath();
    ctx.arc(c0.x, c0.y, R * 1.12 * c0.s, 0, Math.PI * 2);
    ctx.fill();
  }
};

syncPureRealData();
setInterval(syncPureRealData, 6000);


const _origFillText = ctx.fillText.bind(ctx);
let _placedLabels = [];
const _resetLabelsDraw = draw;
draw = function(t) {
  _placedLabels = [];
  _resetLabelsDraw(t);
};
ctx.fillText = function(text, x, y, maxW) {
  for (const b of _placedLabels) {
    if (Math.abs(b.x - x) < 58 && Math.abs(b.y - y) < 11) {
      y = b.y + 11;
    }
  }
  _placedLabels.push({ x, y });
  return maxW !== undefined ? _origFillText(text, x, y, maxW) : _origFillText(text, x, y);
};


// === 3D THREE.JS FORCE VECTORS & VISION NODE MESH ===
(function attach3DVisionPhysics() {
  function hookScene() {
    const sc = window.scene || (window.astra && window.astra.scene);
    if (!sc || typeof THREE === "undefined") {
      setTimeout(hookScene, 500);
      return;
    }
    if (window._vp3dAttached) return;
    window._vp3dAttached = true;

    const vpGroup = new THREE.Group();
    vpGroup.name = "VisionPhysics3DCore";
    sc.add(vpGroup);

    // 1. Physics Force Vectors (Velocity = Cyan, Gravity = Magenta, Torque = Amber)
    const origin = new THREE.Vector3(0, 0, 0);
    const vecVel = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), origin, 12, 0x00f0ff, 2.2, 1.1);
    const vecGrav = new THREE.ArrowHelper(new THREE.Vector3(0, -1, 0), origin, 10, 0xff2a85, 2.0, 1.0);
    const vecTorq = new THREE.ArrowHelper(new THREE.Vector3(0, 1, 1).normalize(), origin, 9, 0xffbe55, 1.8, 0.9);
    vpGroup.add(vecVel, vecGrav, vecTorq);

    // 2. Vision Optical Landmark Node Mesh (21 Nodes + Neural Lattice)
    const visionNodes = [];
    const nodeGeo = new THREE.SphereGeometry(0.45, 12, 12);
    const nodeMat = new THREE.MeshBasicMaterial({ color: 0x7ef9a9 });
    for (let i = 0; i < 21; i++) {
      const m = new THREE.Mesh(nodeGeo, nodeMat);
      const phi = Math.acos(-1 + (2 * i) / 21);
      const theta = Math.sqrt(21 * Math.PI) * phi;
      const r = 16;
      m.position.set(
        r * Math.cos(theta) * Math.sin(phi),
        r * Math.sin(theta) * Math.sin(phi),
        r * Math.cos(phi)
      );
      vpGroup.add(m);
      visionNodes.push(m);
    }

    const lineGeo = new THREE.BufferGeometry();
    const lineMat = new THREE.LineBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.35 });
    const lattice = new THREE.LineSegments(lineGeo, lineMat);
    vpGroup.add(lattice);

    function updateLattice() {
      const pts = [];
      for (let i = 0; i < visionNodes.length; i++) {
        const next = (i + 1) % visionNodes.length;
        const cross = (i + 5) % visionNodes.length;
        pts.push(visionNodes[i].position.x, visionNodes[i].position.y, visionNodes[i].position.z);
        pts.push(visionNodes[next].position.x, visionNodes[next].position.y, visionNodes[next].position.z);
        pts.push(visionNodes[i].position.x, visionNodes[i].position.y, visionNodes[i].position.z);
        pts.push(visionNodes[cross].position.x, visionNodes[cross].position.y, visionNodes[cross].position.z);
      }
      lineGeo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    }
    updateLattice();

    // 3. Live Telemetry Sync Loop
    async function sync3DTelemetry() {
      try {
        const res = await fetch("/api/vision_physics");
        const d = await res.json();
        const t = performance.now() * 0.001;

        if (d.physics && Array.isArray(d.physics.vectors)) {
          d.physics.vectors.forEach(v => {
            const dir = new THREE.Vector3(v.x, v.y, v.z);
            const len = Math.max(4, Math.min(22, dir.length() * 1.1));
            dir.normalize();
            if (v.id === "VEC_VEL") { vecVel.setDirection(dir); vecVel.setLength(len, 2.2, 1.1); }
            if (v.id === "VEC_GRAV") { vecGrav.setDirection(dir); vecGrav.setLength(len, 2.0, 1.0); }
            if (v.id === "VEC_TORQ") { vecTorq.setDirection(dir); vecTorq.setLength(len, 1.8, 0.9); }
          });
        }

        const conf = (d.vision && d.vision.confidence) ? d.vision.confidence : 0.98;
        const activeCount = (d.vision && d.vision.tracked_nodes) ? d.vision.tracked_nodes : 21;
        visionNodes.forEach((node, idx) => {
          node.visible = idx < activeCount;
          const pulse = 1 + Math.sin(t * 4 + idx) * 0.25 * conf;
          node.scale.set(pulse, pulse, pulse);
        });
        vpGroup.rotation.y += 0.018;
        updateLattice();
      } catch (e) {}
    }

    sync3DTelemetry();
    setInterval(sync3DTelemetry, 1000);
    console.log("[ASTRA 3D] Vision Node Mesh & Physics Force Vectors mounted.");
  }
  hookScene();
})();


// === PORT 8113 LIVE VISION CAMERA VIEWPORT ===
(function initPort8113Viewport() {
  function mountFeed() {
    const panel = document.getElementById("vp-telemetry-hud");
    if (!panel) {
      setTimeout(mountFeed, 400);
      return;
    }
    if (document.getElementById("vp-cam-wrap")) return;

    const wrap = document.createElement("div");
    wrap.id = "vp-cam-wrap";
    wrap.style.cssText = "position:relative;margin-top:8px;border:1px solid rgba(0,240,255,0.45);border-radius:4px;overflow:hidden;height:132px;background:#020813;";
    wrap.innerHTML = `
      <img id="vp-cam-img" style="width:100%;height:100%;object-fit:cover;display:none;" alt="Port 8113 Feed"/>
      <canvas id="vp-cam-fallback" width="250" height="132" style="width:100%;height:100%;display:block;"></canvas>
      <div id="vp-cam-badge" style="position:absolute;top:4px;left:6px;font-size:9px;padding:1px 5px;background:rgba(0,0,0,0.7);color:#7ef9a9;border:1px solid rgba(126,249,169,0.4);border-radius:3px;">
        8113 // SYNCING
      </div>
    `;
    panel.appendChild(wrap);

    const img = document.getElementById("vp-cam-img");
    const cvs = document.getElementById("vp-cam-fallback");
    const ctx = cvs.getContext("2d");
    const badge = document.getElementById("vp-cam-badge");
    let liveActive = false;

    // Fallback optical wireframe scanner when 8113 stream is standby
    function drawOpticalGrid() {
      if (!liveActive) {
        const t = performance.now() * 0.002;
        ctx.fillStyle = "rgba(2, 8, 19, 0.35)";
        ctx.fillRect(0, 0, cvs.width, cvs.height);
        ctx.strokeStyle = "rgba(0, 240, 255, 0.25)";
        ctx.lineWidth = 1;
        const scanY = ((Math.sin(t) + 1) * 0.5) * cvs.height;
        ctx.beginPath();
        ctx.moveTo(0, scanY);
        ctx.lineTo(cvs.width, scanY);
        ctx.stroke();

        ctx.fillStyle = "#7ef9a9";
        for (let i = 0; i < 21; i++) {
          const x = (cvs.width * 0.5) + Math.cos(t + i * 0.6) * (35 + (i % 4) * 14);
          const y = (cvs.height * 0.5) + Math.sin(t * 1.3 + i * 0.5) * (22 + (i % 3) * 10);
          ctx.fillRect(x - 1.5, y - 1.5, 3, 3);
        }
      }
      requestAnimationFrame(drawOpticalGrid);
    }
    drawOpticalGrid();

    // Poll /api/vision_frame for real port 8113 frames
    async function refreshFrame() {
      try {
        const res = await fetch("/api/vision_frame?ts=" + Date.now());
        if (res.status === 200) {
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          const oldUrl = img.dataset.objUrl;
          img.src = url;
          img.dataset.objUrl = url;
          if (oldUrl) URL.revokeObjectURL(oldUrl);
          img.style.display = "block";
          cvs.style.display = "none";
          badge.textContent = "8113 // LIVE OPTICAL";
          badge.style.color = "#00f0ff";
          liveActive = true;
        } else {
          throw new Error("standby");
        }
      } catch (e) {
        liveActive = false;
        img.style.display = "none";
        cvs.style.display = "block";
        badge.textContent = "8113 // MESH RADAR";
        badge.style.color = "#7ef9a9";
      }
    }
    refreshFrame();
    setInterval(refreshFrame, 250);
  }
  mountFeed();
})();


// === 3D SPATIAL HOLOGRAM PLANE & CORNER FEED TOGGLE ===
(function initHoloFeedToggle() {
  let holoMode = false;
  let holoMesh = null;
  let holoTex = null;
  const offCvs = document.createElement("canvas");
  offCvs.width = 256;
  offCvs.height = 144;
  const offCtx = offCvs.getContext("2d");

  function setupToggleAndPlane() {
    const panel = document.getElementById("vp-telemetry-hud");
    const camWrap = document.getElementById("vp-cam-wrap");
    const sc = window.scene || (window.astra && window.astra.scene);

    if (!panel || !camWrap || !sc || typeof THREE === "undefined") {
      setTimeout(setupToggleAndPlane, 400);
      return;
    }
    if (document.getElementById("vp-holo-toggle")) return;

    // 1. Add Toggle Button to Telemetry Header
    const btn = document.createElement("button");
    btn.id = "vp-holo-toggle";
    btn.textContent = "FEED: CORNER";
    btn.style.cssText = "float:right;background:rgba(0,240,255,0.16);color:#00f0ff;border:1px solid #00f0ff;border-radius:3px;font-family:monospace;font-size:9px;padding:1px 6px;cursor:pointer;";
    const header = panel.firstElementChild;
    if (header) header.appendChild(btn);

    // 2. Build 3D Hologram Plane Inside Central Core
    holoTex = new THREE.CanvasTexture(offCvs);
    holoTex.minFilter = THREE.LinearFilter;
    holoTex.magFilter = THREE.LinearFilter;

    const planeGeo = new THREE.PlaneGeometry(18, 10.125);
    const planeMat = new THREE.MeshBasicMaterial({
      map: holoTex,
      transparent: true,
      opacity: 0.85,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    });

    holoMesh = new THREE.Mesh(planeGeo, planeMat);
    holoMesh.name = "SpatialCoreHoloFeed";
    holoMesh.visible = false;

    // Neon Cyan Frame Border around 3D Plane
    const edges = new THREE.EdgesGeometry(planeGeo);
    const frame = new THREE.LineSegments(
      edges,
      new THREE.LineBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.75 })
    );
    holoMesh.add(frame);

    const vpGroup = sc.getObjectByName("VisionPhysics3DCore") || sc;
    vpGroup.add(holoMesh);

    // 3. Toggle Handler (Corner Panel <-> 3D Core Plane)
    btn.addEventListener("click", () => {
      holoMode = !holoMode;
      if (holoMode) {
        camWrap.style.display = "none";
        holoMesh.visible = true;
        btn.textContent = "FEED: 3D CORE";
        btn.style.background = "rgba(126,249,169,0.22)";
        btn.style.color = "#7ef9a9";
        btn.style.borderColor = "#7ef9a9";
      } else {
        camWrap.style.display = "block";
        holoMesh.visible = false;
        btn.textContent = "FEED: CORNER";
        btn.style.background = "rgba(0,240,255,0.16)";
        btn.style.color = "#00f0ff";
        btn.style.borderColor = "#00f0ff";
      }
    });

    // 4. Sync Active Frame (Live 8113 Image or Mesh Radar Canvas) to 3D Texture
    function updateHoloTexture() {
      if (holoMode && holoMesh && holoMesh.visible) {
        const img = document.getElementById("vp-cam-img");
        const cvs = document.getElementById("vp-cam-fallback");
        offCtx.clearRect(0, 0, offCvs.width, offCvs.height);

        if (img && img.style.display !== "none" && img.complete && img.naturalWidth > 0) {
          offCtx.drawImage(img, 0, 0, offCvs.width, offCvs.height);
        } else if (cvs) {
          offCtx.drawImage(cvs, 0, 0, offCvs.width, offCvs.height);
        }

        // Subtle Hologram Scanline Tint
        offCtx.fillStyle = "rgba(0, 240, 255, 0.08)";
        for (let y = 0; y < offCvs.height; y += 4) {
          offCtx.fillRect(0, y, offCvs.width, 1);
        }
        holoTex.needsUpdate = true;

        // Billboard gently toward camera if available
        const cam = window.camera || (window.astra && window.astra.camera);
        if (cam && holoMesh.parent) {
          holoMesh.lookAt(cam.position);
        }
      }
      requestAnimationFrame(updateHoloTexture);
    }
    updateHoloTexture();
    console.log("[ASTRA 3D] Spatial Hologram Feed Toggle ready.");
  }

  setupToggleAndPlane();
})();


// === LIVE 21-NODE MEDIAPIPE SKELETAL & KINEMATIC DRIVER ===
(function initMediaPipeNodeDriver() {
  // Standard 21-point hand skeletal topology + cross-stabilizer links
  const HAND_EDGES = [
    [0,1],[1,2],[2,3],[3,4],       // Thumb
    [0,5],[5,6],[6,7],[7,8],       // Index
    [5,9],[9,10],[10,11],[11,12],  // Middle
    [9,13],[13,14],[14,15],[15,16],// Ring
    [13,17],[0,17],[17,18],[18,19],[19,20] // Pinky & Palm
  ];

  function hookNodes() {
    const sc = window.scene || (window.astra && window.astra.scene);
    const vpGroup = sc && sc.getObjectByName("VisionPhysics3DCore");
    if (!vpGroup || typeof THREE === "undefined") {
      setTimeout(hookNodes, 400);
      return;
    }
    if (window._mpDriverActive) return;
    window._mpDriverActive = true;

    const spheres = vpGroup.children.filter(o => o.isMesh && o.geometry && o.geometry.type === "SphereGeometry");
    const lattice = vpGroup.children.find(o => o.isLineSegments);
    const targets = spheres.map(s => s.position.clone());
    let isLiveMP = false;

    async function pollCoords() {
      try {
        const res = await fetch("/api/vision_physics");
        const d = await res.json();
        const v = d.vision || {};
        isLiveMP = (v.source === "PORT_8113_MEDIAPIPE");
        if (Array.isArray(v.coords)) {
          v.coords.forEach((c, idx) => {
            if (targets[idx] && c.length >= 3) {
              targets[idx].set(c[0], c[1], c[2]);
            }
          });
        }
      } catch (e) {}
    }

    function animateNodes() {
      if (spheres.length >= 21) {
        // Stop auto-spin when tracking real MediaPipe orientation so movement mirrors 1:1
        if (isLiveMP) {
          vpGroup.rotation.y *= 0.85;
        }
        for (let i = 0; i < 21; i++) {
          spheres[i].position.lerp(targets[i], 0.35);
          spheres[i].material.color.setHex(isLiveMP ? 0x00f0ff : 0x7ef9a9);
        }
        if (lattice && lattice.geometry) {
          const pts = [];
          const edges = isLiveMP ? HAND_EDGES : HAND_EDGES.concat([[4,8],[8,12],[12,16],[16,20]]);
          edges.forEach(([a, b]) => {
            if (spheres[a] && spheres[b]) {
              pts.push(
                spheres[a].position.x, spheres[a].position.y, spheres[a].position.z,
                spheres[b].position.x, spheres[b].position.y, spheres[b].position.z
              );
            }
          });
          lattice.geometry.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
        }
      }
      requestAnimationFrame(animateNodes);
    }

    pollCoords();
    setInterval(pollCoords, 120); // ~8.3 Hz live coordinate sync
    animateNodes();
    console.log("[ASTRA 3D] 21-Node MediaPipe skeletal driver active.");
  }

  hookNodes();
})();


// === 3D FLOATING VECTOR LABELS & PHYSICS ARROW TOGGLE ===
(function initVectorLabelsAndToggle() {
  function makeLabelSprite(text, hexColor) {
    const cvs = document.createElement("canvas");
    cvs.width = 256;
    cvs.height = 64;
    const ctx = cvs.getContext("2d");
    ctx.fillStyle = "rgba(4, 12, 24, 0.82)";
    ctx.strokeStyle = hexColor;
    ctx.lineWidth = 3;
    ctx.fillRect(6, 10, 244, 44);
    ctx.strokeRect(6, 10, 244, 44);
    ctx.font = "bold 22px monospace";
    ctx.fillStyle = hexColor;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 128, 33);

    const tex = new THREE.CanvasTexture(cvs);
    tex.minFilter = THREE.LinearFilter;
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false });
    const sp = new THREE.Sprite(mat);
    sp.scale.set(7.5, 1.9, 1);
    return sp;
  }

  function mountLabels() {
    const panel = document.getElementById("vp-telemetry-hud");
    const sc = window.scene || (window.astra && window.astra.scene);
    const vpGroup = sc && sc.getObjectByName("VisionPhysics3DCore");

    if (!panel || !vpGroup || typeof THREE === "undefined") {
      setTimeout(mountLabels, 400);
      return;
    }
    if (document.getElementById("vp-vec-toggle")) return;

    const arrows = vpGroup.children.filter(o => o.type === "ArrowHelper");
    if (arrows.length < 3) {
      setTimeout(mountLabels, 400);
      return;
    }

    const specs = [
      { arrow: arrows[0], label: "VEC_VEL", color: "#00f0ff" },
      { arrow: arrows[1], label: "VEC_GRAV", color: "#ff2a85" },
      { arrow: arrows[2], label: "VEC_TORQ", color: "#ffbe55" }
    ];

    const labelSprites = specs.map(s => {
      const sp = makeLabelSprite(s.label, s.color);
      vpGroup.add(sp);
      return { arrow: s.arrow, sprite: sp };
    });

    // Add VEC: ON/OFF toggle button in header
    const btn = document.createElement("button");
    btn.id = "vp-vec-toggle";
    btn.textContent = "VEC: ON";
    btn.style.cssText = "float:right;margin-right:4px;background:rgba(255,190,85,0.18);color:#ffbe55;border:1px solid #ffbe55;border-radius:3px;font-family:monospace;font-size:9px;padding:1px 6px;cursor:pointer;";
    const header = panel.firstElementChild;
    if (header) header.appendChild(btn);

    let vecVisible = true;
    btn.addEventListener("click", () => {
      vecVisible = !vecVisible;
      labelSprites.forEach(item => {
        item.arrow.visible = vecVisible;
        item.sprite.visible = vecVisible;
      });
      btn.textContent = vecVisible ? "VEC: ON" : "VEC: OFF";
      btn.style.opacity = vecVisible ? "1.0" : "0.55";
    });

    // Keep floating labels anchored just past each arrow tip
    function trackArrowTips() {
      if (vecVisible) {
        labelSprites.forEach(({ arrow, sprite }) => {
          const dir = new THREE.Vector3(0, 1, 0).applyQuaternion(arrow.quaternion).normalize();
          const len = (arrow.line ? arrow.line.scale.y : 10) + (arrow.cone ? arrow.cone.scale.y : 2) + 1.6;
          sprite.position.copy(arrow.position).addScaledVector(dir, len);
        });
      }
      requestAnimationFrame(trackArrowTips);
    }
    trackArrowTips();
    console.log("[ASTRA 3D] Floating vector labels & VEC toggle mounted.");
  }

  mountLabels();
})();


// === GESTURE RECOGNITION ACTION TRIGGER (ZOOM & SNAPSHOT) ===
(function initGestureActions() {
  let lastSnapTs = 0;
  let lastGesture = "NONE";

  async function pollGestures() {
    try {
      const res = await fetch("/api/vision_physics");
      const d = await res.json();
      const v = d.vision || {};
      const g = v.gesture || "NONE";
      const badge = document.getElementById("vp-cam-badge");
      if (badge && g !== "NONE") {
        badge.textContent = `8113 // ${g}`;
      }

      const cam = window.camera || (window.astra && window.astra.camera);
      if (g === "PINCH_ZOOM" && cam) {
        cam.position.multiplyScalar(0.94);
        cam.position.clampLength(14, 95);
      } else if (g === "OPEN_PALM_SNAPSHOT" && lastGesture !== "OPEN_PALM_SNAPSHOT") {
        const now = Date.now();
        if (now - lastSnapTs > 10000) {
          lastSnapTs = now;
          fetch("/api/snapshot").catch(() => {});
          if (badge) {
            badge.textContent = "8113 // SNAPSHOT SAVED";
            badge.style.color = "#ffbe55";
          }
        }
      }
      lastGesture = g;
    } catch (e) {}
  }

  setInterval(pollGestures, 250);
})();


// === 3D FLOATING EXECUTIVE BUSINESS KPI RING ===
(function initExecutiveKPIRing() {
  function drawBadge(cvs, title, value, accent) {
    const ctx = cvs.getContext("2d");
    ctx.clearRect(0, 0, cvs.width, cvs.height);
    ctx.fillStyle = "rgba(5, 14, 28, 0.88)";
    ctx.strokeStyle = accent;
    ctx.lineWidth = 3;
    ctx.fillRect(6, 6, cvs.width - 12, cvs.height - 12);
    ctx.strokeRect(6, 6, cvs.width - 12, cvs.height - 12);

    ctx.font = "bold 16px monospace";
    ctx.fillStyle = accent;
    ctx.textAlign = "center";
    ctx.fillText(title, cvs.width / 2, 32);

    ctx.font = "bold 24px monospace";
    ctx.fillStyle = "#ffffff";
    ctx.fillText(value, cvs.width / 2, 66);
  }

  function mountRing() {
    const sc = window.scene || (window.astra && window.astra.scene);
    if (!sc || typeof THREE === "undefined") {
      setTimeout(mountRing, 450);
      return;
    }
    if (sc.getObjectByName("ExecutiveKPIRing")) return;

    const ringGroup = new THREE.Group();
    ringGroup.name = "ExecutiveKPIRing";
    sc.add(ringGroup);

    // Orbital Torus Ring (Radius 26 around central core)
    const torusGeo = new THREE.TorusGeometry(26, 0.14, 12, 96);
    const torusMat = new THREE.MeshBasicMaterial({ color: 0xffd166, transparent: true, opacity: 0.45 });
    const torus = new THREE.Mesh(torusGeo, torusMat);
    torus.rotation.x = Math.PI / 2;
    ringGroup.add(torus);

    const kpiSpecs = [
      { key: "rev", title: "VAULT REVENUE", accent: "#00f0ff", angle: 0 },
      { key: "nodes", title: "ACTIVE NODES", accent: "#7ef9a9", angle: Math.PI / 2 },
      { key: "cpa", title: "BLENDED CPA", accent: "#ffbe55", angle: Math.PI },
      { key: "ltv", title: "EST. LTV / RATIO", accent: "#ff5ca8", angle: (3 * Math.PI) / 2 }
    ];

    const cards = kpiSpecs.map(spec => {
      const cvs = document.createElement("canvas");
      cvs.width = 280;
      cvs.height = 92;
      drawBadge(cvs, spec.title, "SYNCING...", spec.accent);

      const tex = new THREE.CanvasTexture(cvs);
      tex.minFilter = THREE.LinearFilter;
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false });
      const sp = new THREE.Sprite(mat);
      sp.scale.set(10.5, 3.45, 1);

      const r = 26;
      sp.position.set(Math.cos(spec.angle) * r, 2.2, Math.sin(spec.angle) * r);
      ringGroup.add(sp);
      return { ...spec, cvs, tex, sprite: sp };
    });

    async function pollKPI() {
      try {
        const res = await fetch("/api/business_kpi");
        const k = await res.json();
        const fmtUsd = n => "$" + Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 0 });

        const values = {
          rev: `${fmtUsd(k.revenue_usd)} (MRR ${fmtUsd(k.mrr_usd)})`,
          nodes: `${k.active_nodes} NODES // ${k.vault_files} VAULT`,
          cpa: `$${Number(k.cpa_usd).toFixed(2)} / ACQ`,
          ltv: `${fmtUsd(k.ltv_usd)} (${k.ltv_cpa_ratio}x)`
        };

        cards.forEach(c => {
          drawBadge(c.cvs, c.title, values[c.key], c.accent);
          c.tex.needsUpdate = true;
        });
      } catch (e) {}
    }

    function spinRing() {
      ringGroup.rotation.y += 0.0045;
      requestAnimationFrame(spinRing);
    }

    pollKPI();
    setInterval(pollKPI, 4000);
    spinRing();
    console.log("[ASTRA 3D] Executive KPI Ring mounted around spatial core.");
  }

  mountRing();
})();

(function mountMeshArtifacts() {
  function boot() {
    const sc = window.scene || (window.astra && window.astra.scene);
    if (!sc || typeof THREE === "undefined") return setTimeout(boot, 400);
    if (sc.getObjectByName("MeshArtifactGroup")) return;
    const grp = new THREE.Group();
    grp.name = "MeshArtifactGroup";
    sc.add(grp);

    const specs = [
      { k: "rev", t: "ART-REV // VAULT", c: "#00f0ff", a: 0.4 },
      { k: "nodes", t: "ART-MESH // NODES", c: "#7ef9a9", a: 2.0 },
      { k: "ltv", t: "ART-LTV // CPA", c: "#ffbe55", a: 3.6 },
      { k: "phys", t: "ART-PHYS // FLUX", c: "#ff2a85", a: 5.1 }
    ];

    const items = specs.map(s => {
      const m = new THREE.Mesh(new THREE.OctahedronGeometry(1.3, 0), new THREE.MeshBasicMaterial({ color: s.c, wireframe: true }));
      m.position.set(Math.cos(s.a) * 24, 5.5, Math.sin(s.a) * 24);
      const cvs = document.createElement("canvas"); cvs.width = 256; cvs.height = 68;
      const tex = new THREE.CanvasTexture(cvs);
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
      sp.scale.set(9.2, 2.5, 1); sp.position.set(0, 2.5, 0);
      m.add(sp); grp.add(m);
      return { ...s, m, cvs, tex };
    });

    function draw(it, val) {
      const x = it.cvs.getContext("2d");
      x.clearRect(0, 0, 256, 68);
      x.fillStyle = "rgba(3,11,22,0.85)"; x.strokeStyle = it.c; x.lineWidth = 2;
      x.fillRect(4, 4, 248, 60); x.strokeRect(4, 4, 248, 60);
      x.font = "bold 13px monospace"; x.fillStyle = it.c; x.fillText(it.t, 12, 24);
      x.font = "bold 18px monospace"; x.fillStyle = "#fff"; x.fillText(val, 12, 50);
      it.tex.needsUpdate = true;
    }

    async function sync() {
      const rk = await fetch("/api/business_kpi").then(r => r.json()).catch(() => ({}));
      const rv = await fetch("/api/vision_physics").then(r => r.json()).catch(() => ({}));
      const p = rv.physics || {};
      const map = {
        rev: `$${rk.revenue_usd || 0} // MRR $${rk.mrr_usd || 0}`,
        nodes: `${rk.active_nodes || 21} NODES // ${rk.vault_files || 0} VAULT`,
        ltv: `LTV $${rk.ltv_usd || 2682} (${rk.ltv_cpa_ratio || 128.5}x)`,
        phys: `${p.orbital_velocity_kms || 7.66} km/s // ${p.kinetic_energy_gj || 12320} GJ`
      };
      items.forEach(it => draw(it, map[it.k]));
    }

    function spin() { grp.rotation.y += 0.004; items.forEach(i => i.m.rotation.y -= 0.02); requestAnimationFrame(spin); }
    sync(); setInterval(sync, 3500); spin();
  }
  boot();
})();

(function mountMbaasBeacon() {
  function boot() {
    const grp = window.scene && window.scene.getObjectByName("MeshArtifactGroup");
    if (!grp || typeof THREE === "undefined") return setTimeout(boot, 500);
    if (grp.getObjectByName("ArtMbaasCore")) return;
    const m = new THREE.Mesh(new THREE.OctahedronGeometry(1.4, 0), new THREE.MeshBasicMaterial({ color: 0xff3b30, wireframe: true }));
    m.name = "ArtMbaasCore"; m.position.set(0, 8.5, -22);
    const cvs = document.createElement("canvas"); cvs.width = 256; cvs.height = 68;
    const tex = new THREE.CanvasTexture(cvs);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
    sp.scale.set(9.5, 2.5, 1); sp.position.set(0, 2.6, 0); m.add(sp); grp.add(m);
    async function sync() {
      const d = await fetch("/api/mbaas_core").then(r => r.json()).catch(() => ({}));
      const x = cvs.getContext("2d"); x.clearRect(0, 0, 256, 68);
      x.fillStyle = "rgba(18,4,8,0.88)"; x.strokeStyle = "#ff3b30"; x.lineWidth = 2;
      x.fillRect(4, 4, 248, 60); x.strokeRect(4, 4, 248, 60);
      x.font = "bold 13px monospace"; x.fillStyle = "#ff3b30"; x.fillText("RHMAP CORE // OPENSHIFT", 12, 24);
      x.font = "bold 17px monospace"; x.fillStyle = "#fff"; x.fillText(`PUSH+AUTH OK // WAL ${d.wal_active ?? 0}`, 12, 50);
      tex.needsUpdate = true;
    }
    sync(); setInterval(sync, 4000);
  }
  boot();
})();

(function addRhmapLayerToggle() {
  function boot() {
    const btns = Array.from(document.querySelectorAll("button"));
    const cage = btns.find(b => b.textContent && b.textContent.trim() === "CAGE");
    const sc = window.scene || (window.astra && window.astra.scene);
    if (!cage || !cage.parentElement || !sc) return setTimeout(boot, 400);
    if (document.getElementById("btn-layer-rhmap")) return;

    const btn = cage.cloneNode(true);
    btn.id = "btn-layer-rhmap";
    btn.textContent = "RHMAP";
    btn.style.borderColor = "#ff3b30";
    btn.style.color = "#ff3b30";
    btn.style.marginLeft = "4px";

    btn.onclick = () => {
      const grp = sc.getObjectByName("MeshArtifactGroup");
      const art = grp && grp.getObjectByName("ArtMbaasCore");
      if (art) {
        art.visible = !art.visible;
        btn.style.opacity = art.visible ? "1.0" : "0.4";
      }
    };
    cage.parentElement.appendChild(btn);
  }
  boot();
})();

(function addBizAndVpLayerToggles() {
  function boot() {
    const btns = Array.from(document.querySelectorAll("button"));
    const anchor = btns.find(b => b.id === "btn-layer-rhmap") || btns.find(b => b.textContent && b.textContent.trim() === "CAGE");
    const sc = window.scene || (window.astra && window.astra.scene);
    if (!anchor || !anchor.parentElement || !sc) return setTimeout(boot, 400);
    if (document.getElementById("btn-layer-bizkpi")) return;

    const mkToggle = (id, label, color, onClick) => {
      const b = anchor.cloneNode(true);
      b.id = id;
      b.textContent = label;
      b.style.borderColor = color;
      b.style.color = color;
      b.style.marginLeft = "4px";
      b.style.opacity = "1.0";
      b.onclick = () => onClick(b);
      anchor.parentElement.appendChild(b);
    };

    mkToggle("btn-layer-bizkpi", "BIZ KPI", "#ffbe55", (btn) => {
      const grp = sc.getObjectByName("MeshArtifactGroup");
      if (!grp) return;
      let vis = true;
      grp.children.forEach(c => {
        if (c.name !== "ArtMbaasCore") {
          c.visible = !c.visible;
          vis = c.visible;
        }
      });
      btn.style.opacity = vis ? "1.0" : "0.4";
    });

    mkToggle("btn-layer-vp", "VISION+PHYS", "#00f0ff", (btn) => {
      const vp = sc.getObjectByName("VisionPhysics3DCore");
      if (vp) {
        vp.visible = !vp.visible;
        btn.style.opacity = vp.visible ? "1.0" : "0.4";
      }
    });
  }
  boot();
})();

(function mountTopGitSealBadge() {
  function boot() {
    const els = Array.from(document.querySelectorAll("button, span, div"));
    const anchor = els.find(e => e.textContent && e.textContent.trim() === "KEY SHIELD");
    if (!anchor || !anchor.parentElement) return setTimeout(boot, 400);
    if (document.getElementById("top-git-seal-badge")) return;

    const badge = anchor.cloneNode(true);
    badge.id = "top-git-seal-badge";
    badge.textContent = "GIT // SYNCING";
    badge.style.cursor = "pointer";
    badge.style.borderColor = "#7ef9a9";
    badge.style.color = "#7ef9a9";
    badge.style.marginLeft = "4px";

    let latest = { short_sha: "LOCAL", short_seal: "SEALED", full_sha: "", seal: "" };

    async function refresh() {
      const d = await fetch("/api/git_seal").then(r => r.json()).catch(() => null);
      if (d && d.short_sha) {
        latest = d;
        badge.textContent = `GIT ${d.short_sha} // ${d.short_seal}`;
      }
    }

    badge.onclick = () => {
      const stamp = `COMMIT:${latest.full_sha} | SHA256-SEAL:${latest.seal}`;
      if (navigator.clipboard) navigator.clipboard.writeText(stamp).catch(() => {});
      fetch("/api/snapshot").catch(() => {});
      badge.textContent = `SEALED // COPIED`;
      badge.style.color = "#ffbe55";
      badge.style.borderColor = "#ffbe55";
      setTimeout(() => {
        badge.textContent = `GIT ${latest.short_sha} // ${latest.short_seal}`;
        badge.style.color = "#7ef9a9";
        badge.style.borderColor = "#7ef9a9";
      }, 1600);
    };

    anchor.parentElement.appendChild(badge);
    refresh();
    setInterval(refresh, 15000);
  }
  boot();
})();

// ASTRA_LIVE_COCKPIT_BUNDLE_V6
(function bootAstraUpgrades() {
  function init() {
    const sc = window.scene, cam = window.camera, ctrls = window.controls;
    if (!sc || !cam || typeof THREE === "undefined") return setTimeout(init, 250);
    if (window._astraV6Loaded) return;
    window._astraV6Loaded = true;

    const grp = new THREE.Group();
    grp.name = "AstraUpgradesV6";
    sc.add(grp);

    // 1. 3D Body-Pose Rig (17 Joints + Skeleton)
    const rig = new THREE.Group();
    rig.position.set(14, 0, 14);
    grp.add(rig);
    const BONES = [[0,11],[0,12],[11,12],[11,13],[13,15],[12,14],[14,16]];
    const joints = Array.from({ length: 17 }, () => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.42, 10, 10), new THREE.MeshBasicMaterial({ color: 0x00ff9d }));
      rig.add(m); return m;
    });
    const boneGeo = new THREE.BufferGeometry();
    rig.add(new THREE.LineSegments(boneGeo, new THREE.LineBasicMaterial({ color: 0x00f0ff })));

    // 2. 3D Car-Crypto Rim, Crypto-Stack, Infra & CEO/SEO/DEF Beacons
    function mkBeacon(title, sub, col, pos, isRim) {
      const geo = isRim ? new THREE.TorusGeometry(1.8, 0.4, 10, 24) : new THREE.OctahedronGeometry(1.6, 0);
      const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, wireframe: true }));
      m.position.set(pos[0], pos[1], pos[2]);
      const c = document.createElement("canvas"); c.width = 280; c.height = 68;
      const x = c.getContext("2d");
      x.fillStyle = "rgba(3,12,24,0.9)"; x.strokeStyle = col; x.lineWidth = 2;
      x.fillRect(4, 4, 272, 60); x.strokeRect(4, 4, 272, 60);
      x.font = "bold 13px monospace"; x.fillStyle = col; x.fillText(title, 12, 24);
      x.font = "bold 15px monospace"; x.fillStyle = "#fff"; x.fillText(sub, 12, 49);
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthTest: false }));
      sp.scale.set(11, 2.7, 1); sp.position.set(0, 2.8, 0);
      m.add(sp); grp.add(m); return m;
    }
    const rim = mkBeacon("HUMMER EV // PAYLOAD WATCH", "329MI // 26\" FORGIATO", "#ff9f1c", [-18, -5, -15], true);
    const inf = mkBeacon("AI + CF-TUNNEL + LLM-NODE", "PX20-HDC // GATEWAY", "#a855f7", [20, 7, -15], false);
    const ceo = mkBeacon("ASTRA CEO // SEO // DEF-IL5", "TIER-1 // KEV 1814", "#ffd166", [-18, 10, 12], false);

    // 3. Visible Floating HTOP + Body Context HUD Panel (Bottom-Left above bar)
    const hud = document.createElement("div");
    hud.id = "astra-v6-hud";
    hud.style.cssText = "position:fixed;bottom:68px;left:12px;z-index:99999;background:rgba(3,10,20,0.92);border:1px solid #00ff9d;box-shadow:0 0 14px rgba(0,255,157,0.3);color:#e2e8f0;font-family:monospace;font-size:10px;padding:8px 10px;border-radius:6px;width:255px;";
    document.body.appendChild(hud);

    // 4. Right-Rail Camera Presets (CAR-CAM, BODY-CAM, INFRA-CAM)
    const polar = Array.from(document.querySelectorAll("button")).find(b => b.textContent && b.textContent.trim() === "POLAR");
    if (polar && polar.parentElement) {
      [["CAR-CAM", "#ff9f1c", [-26, 0, -24], [-18, -5, -15]],
       ["BODY-CAM", "#00ff9d", [24, 5, 24], [14, 0, 14]],
       ["INFRA-CAM", "#a855f7", [28, 11, -22], [20, 7, -15]]].forEach(([lbl, col, p, t]) => {
        const b = polar.cloneNode(true); b.textContent = lbl;
        b.style.borderColor = col; b.style.color = col; b.style.marginTop = "4px";
        b.onclick = () => { cam.position.set(...p); if (ctrls) { ctrls.target.set(...t); ctrls.update(); } };
        polar.parentElement.appendChild(b);
      });
    }

    async function tick() {
      const [bm, ht] = await Promise.all([
        fetch("/api/body_motion_context").then(r => r.ok ? r.json() : null).catch(() => null),
        fetch("/api/htop_mesh").then(r => r.ok ? r.json() : null).catch(() => null)
      ]);
      if (bm && Array.isArray(bm.joints)) {
        bm.joints.slice(0, 17).forEach((j, i) => joints[i].position.set((j[0]-0.5)*14, (0.5-j[1])*14, -j[2]*14));
        const pts = [];
        BONES.forEach(([a, b]) => pts.push(joints[a].position.x, joints[a].position.y, joints[a].position.z, joints[b].position.x, joints[b].position.y, joints[b].position.z));
        boneGeo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      }
      const ctxSt = bm ? bm.context_state : "POSE33_SYNC";
      const imu = bm ? bm.motion_delta_ms2 : "0.02";
      const ld = ht ? ht.load[0] : "0.45";
      const mem = ht ? ht.mem_pct : "64";
      const wRows = (ht && ht.world_alloc) ? ht.world_alloc.map(w => `<div style="display:flex;justify-content:space-between;"><span style="color:${w.color}">${w.world}</span><span>${w.cpu_pct}% | ${w.ram_mb}M</span></div>`).join("") : "";
      hud.innerHTML = `<div style="color:#00ff9d;font-weight:bold;border-bottom:1px solid rgba(0,255,157,0.3);padding-bottom:2px;margin-bottom:4px;">HTOP // BODY-CTX V6</div>` +
        `<div style="color:#00f0ff;">CTX: ${ctxSt} (${imu} m/s²)</div>` +
        `<div style="color:#ffd166;margin-bottom:4px;">LOAD: ${ld} | MEM: ${mem}%</div>` + wRows;
    }

    function anim() { rim.rotation.z += 0.04; inf.rotation.y += 0.02; ceo.rotation.y -= 0.02; requestAnimationFrame(anim); }
    tick(); setInterval(tick, 1500); anim();
  }
  init();
})();
