from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
m3d = base / "mesh_3d.py"
txt = m3d.read_text()

if "satellite_flock_cam" not in txt:
    txt = txt.replace(
        "from alstra_webhook import handle_alstra_webhook",
        "from alstra_webhook import handle_alstra_webhook\nfrom satellite_flock_cam import compute_flock_state, OUTBOX as ALSTRA_OUTBOX",
    )
    txt = txt.replace(
        "(BASE / \"mcp_client_config.json\").resolve(),",
        "(BASE / \"mcp_client_config.json\").resolve(),\n    (BASE / \"flock_camera_sync.json\").resolve(),",
    )
    txt = txt.replace(
        '"orbit": load_orbit(),',
        '"orbit": load_orbit(),\n        "flock_cam": compute_flock_state(),\n        "alstra_outbox": json.loads(ALSTRA_OUTBOX.read_text(errors="ignore")) if ALSTRA_OUTBOX.exists() else {},',
    )
    txt = txt.replace(
        'if self.path == "/api/mesh3d": return self.send_raw(json.dumps(snap()).encode(), "application/json")',
        'if self.path == "/api/flock_cam": return self.send_raw(json.dumps(compute_flock_state()).encode(), "application/json")\n        if self.path == "/api/mesh3d": return self.send_raw(json.dumps(snap()).encode(), "application/json")',
    )
    txt = txt.replace(
        'if self.path == "/api/orbit": return self.send_raw(json.dumps(save_orbit(req)).encode(), "application/json")',
        'if self.path == "/api/flock_cam": return self.send_raw(json.dumps(compute_flock_state(req)).encode(), "application/json")\n        if self.path == "/api/orbit": return self.send_raw(json.dumps(save_orbit(req)).encode(), "application/json")',
    )
    m3d.write_text(txt)
    print("MESH3D_FLOCK_AND_OUTBOX_PATCHED")
