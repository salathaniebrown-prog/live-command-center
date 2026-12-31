import os, json, socket, time

DB_NODES = (
    ("PG19-CORE", 5432, "postgres:19-alpine"),
    ("PGBOUNCER-POOL", 6432, "edoburu/pgbouncer"),
    ("ORACLE-FREE-DB", 1521, "oracle-free:latest"),
    ("INFRA-SRE-8125", 8125, "salathanie-infra"),
)

def probe_target(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.35)
        return s.connect_ex((host, int(port))) == 0

def get_db_mesh_telemetry(target_host=None):
    host = target_host or os.getenv("REMOTE_DB_HOST", "localhost")
    nodes = []
    for idx, (label, port, image) in enumerate(DB_NODES):
        check_host = "localhost" if port == 8125 else host
        online = probe_target(check_host, port)
        nodes.append({
            "id": f"db-node-{idx}",
            "label": label,
            "host": check_host,
            "port": port,
            "image": image,
            "status": "ONLINE" if online else "STANDBY_BLUEPRINT",
            "color": "#00ff9d" if online else "#ffaa00",
            "pos": {"x": -6 + (idx * 4), "y": 2.4, "z": -5.0}
        })
    return {"ts": int(time.time()), "target_host": host, "nodes": nodes}

JS_HUD_INJECT = """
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
"""

if __name__ == "__main__":
    os.makedirs(os.path.expanduser("~/projects/GIT-BASH/static/js"), exist_ok=True)
    js_path = os.path.expanduser("~/projects/GIT-BASH/static/js/mesh3d_db_nodes.js")
    with open(js_path, "w") as f:
        f.write(JS_HUD_INJECT.strip() + "\n")
    print(json.dumps({"js_written": js_path, "telemetry": get_db_mesh_telemetry()}, indent=2))
