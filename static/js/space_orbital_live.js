(function initSpaceOrbitalTelemetry(){
  if (!window.THREE || !window.scene) return;
  const old = window.scene.getObjectByName("ASTRA_SPACE_ORBITAL_NET");
  if (old) window.scene.remove(old);

  const grp = new THREE.Group();
  grp.name = "ASTRA_SPACE_ORBITAL_NET";
  grp.position.set(0, 4.4, -3.5);
  window.scene.add(grp);

  // Solar Reactor Star Core + Corona Halo
  const sun = new THREE.Mesh(
    new THREE.IcosahedronGeometry(1.15, 2),
    new THREE.MeshBasicMaterial({ color: 0xffb703, wireframe: true })
  );
  const corona = new THREE.Mesh(
    new THREE.SphereGeometry(1.42, 20, 20),
    new THREE.MeshBasicMaterial({ color: 0xfb8500, wireframe: true, transparent: true, opacity: 0.35 })
  );
  grp.add(sun);
  grp.add(corona);

  // 3 Inclined Solar Harvester Rings + Satellites
  const sats = Array.of();
  const configs = Array.of(
    { r: 2.2, tilt: 0.32, speed: 0.024, color: 0x00f5d4 },
    { r: 3.0, tilt: -0.52, speed: 0.016, color: 0xffd166 },
    { r: 3.9, tilt: 0.82, speed: 0.010, color: 0xff3b6b }
  );

  configs.forEach((cfg, idx) => {
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(cfg.r - 0.02, cfg.r + 0.02, 64),
      new THREE.MeshBasicMaterial({ color: cfg.color, side: THREE.DoubleSide, transparent: true, opacity: 0.55 })
    );
    ring.rotation.x = Math.PI / 2 + cfg.tilt;
    grp.add(ring);

    const sat = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.19, 0),
      new THREE.MeshBasicMaterial({ color: cfg.color })
    );
    grp.add(sat);
    sats.push({ mesh: sat, r: cfg.r, tilt: cfg.tilt, speed: cfg.speed, angle: idx * 2.1 });
  });

  // Top-Left Solar Telemetry HUD Pill
  let pill = document.getElementById("astra-solar-pill");
  if (!pill) {
    pill = document.createElement("div");
    pill.id = "astra-solar-pill";
    pill.style.cssText = "position:fixed;top:12px;left:12px;z-index:9999;background:rgba(6,12,24,0.9);border:1px solid #ffb703;color:#fff3b0;font-family:monospace;font-size:11px;padding:7px 10px;border-radius:6px;pointer-events:none;";
    document.body.appendChild(pill);
  }

  let spinBoost = 1.0;
  async function syncSolar(){
    try {
      const r = await fetch("/api/solar_telemetry");
      const d = await r.json();
      const s = d.solar || {};
      const p = d.device_power || {};
      const kp = Number(s.kp_index || 2.0);
      spinBoost = 0.8 + (kp * 0.25);
      sun.material.color.set(kp >= 5.0 ? "#ff3b6b" : "#ffb703");
      pill.innerHTML = "<b style='color:#ffb703'>[SOLAR & ORBITAL SPINE]</b> (" + s.source + ")<br/>" +
        "IRRADIANCE: " + s.irradiance_wm2 + " W/m2 | Kp: " + kp + " | BATT: " + p.pct + "% (" + p.status + ")";
    } catch (e) {}
  }

  function animateSpace(){
    requestAnimationFrame(animateSpace);
    sun.rotation.y += 0.008 * spinBoost;
    corona.rotation.y -= 0.005 * spinBoost;
    sats.forEach((s) => {
      s.angle += s.speed * spinBoost;
      const x = Math.cos(s.angle) * s.r;
      const z = Math.sin(s.angle) * s.r;
      s.mesh.position.set(x, -z * Math.sin(s.tilt), z * Math.cos(s.tilt));
      s.mesh.rotation.y += 0.05;
    });
  }
  setInterval(syncSolar, 5000);
  syncSolar();
  animateSpace();
})();
