(function initDbMeshNodes(){
  if (!window.THREE || !window.scene) return;
  const group = new THREE.Group();
  group.name = "DB_IAC_MESH_GROUP";
  window.scene.add(group);
  const meshMap = new Map();

  async function syncDbNodes(){
    try {
      const res = await fetch('/api/mesh3d_db_nodes');
      const data = await res.json();
      const items = Array.of(...(data.nodes || Array.of()));
      items.forEach((n) => {
        let pod = meshMap.get(n.id);
        if (!pod) {
          const geo = new THREE.OctahedronGeometry(0.55, 1);
          const mat = new THREE.MeshBasicMaterial({ color: n.color, wireframe: true });
          pod = new THREE.Mesh(geo, mat);
          pod.position.set(n.pos.x, n.pos.y, n.pos.z);
          pod.userData = n;
          group.add(pod);
          meshMap.set(n.id, pod);
        }
        pod.material.color.set(n.color);
        pod.rotation.y += 0.04;
      });
    } catch (e) {}
  }
  setInterval(syncDbNodes, 3000);
  syncDbNodes();
})();
