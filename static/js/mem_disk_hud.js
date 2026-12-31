(function initMemDiskHud(){
  if (document.getElementById("astra-mem-disk-pill")) return;
  const pill = document.createElement("div");
  pill.id = "astra-mem-disk-pill";
  pill.style.cssText = "position:fixed;top:12px;right:12px;z-index:9999;background:rgba(6,12,24,0.92);border:1px solid #00ff9d;color:#e0fbfc;font-family:monospace;font-size:11px;padding:7px 10px;border-radius:6px;";
  document.body.appendChild(pill);

  async function refresh(doTune){
    try {
      const r = await fetch(doTune ? "/api/mem_disk?tune=1" : "/api/mem_disk");
      const d = await r.json();
      pill.innerHTML =
        "<b style='color:#00ff9d'>[RAM & DISK ENGINE]</b> " +
        "<button id='mem-boost-btn' style='background:#00ff9d;color:#060c18;border:0;border-radius:3px;padding:1px 6px;font-weight:bold;cursor:pointer'>BOOST</button><br/>" +
        "RAM: " + d.ram_used_mb + "/" + d.ram_total_mb + " MB (" + d.ram_pct + "%) | ZRAM: " + d.zram_used_mb + " MB<br/>" +
        "DISK FREE: <b>" + d.disk_free_gb + " GB</b> / " + d.disk_total_gb + " GB (" + d.disk_pct + "% used)";
      const btn = document.getElementById("mem-boost-btn");
      if (btn) btn.onclick = () => refresh(true);
    } catch (e) {}
  }
  setInterval(() => refresh(false), 4000);
  refresh(true);
})();
