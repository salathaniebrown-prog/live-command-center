#!/usr/bin/env python3
import hashlib, json, sqlite3, time
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

BASE = Path.home() / "projects/GIT-BASH"
ANS, DB = BASE / "ansible_fabric", BASE / "astra_datalab.db"
OUT = ANS / "rendered"
OUT.mkdir(parents=True, exist_ok=True)

PROFILES = {
    "two_tier_hq": {
        "topology_tier": "2-Tier-HQ", "site_fqdn": "hq.astra.local",
        "groups": {"app_tier": ["hq-web-app-01"]},
        "hostvars": {"hq-web-app-01": {"ansible_host": "10.20.10.11"}},
        "pg_max_connections": 150, "pg_shared_buffers": "1GB", "pg_effective_cache": "3GB",
    },
    "three_tier_dc": {
        "topology_tier": "3-Tier-DC", "site_fqdn": "dc.astra.local",
        "groups": {"app_tier": ["dc-app-01", "dc-app-02"]},
        "hostvars": {"dc-app-01": {"ansible_host": "10.10.20.11"}, "dc-app-02": {"ansible_host": "10.10.20.12"}},
        "pg_max_connections": 500, "pg_shared_buffers": "8GB", "pg_effective_cache": "24GB",
    },
}

def render_all_previews() -> dict:
    ts = int(time.time())
    ng_env = Environment(loader=FileSystemLoader(str(ANS / "roles/nginx_lb/templates")))
    pg_env = Environment(loader=FileSystemLoader(str(ANS / "roles/postgres_db/templates")))
    rendered = []
    for name, ctx in PROFILES.items():
        (OUT / f"{name}_nginx.conf").write_text(ng_env.get_template("nginx.conf.j2").render(**ctx))
        (OUT / f"{name}_postgresql.conf").write_text(pg_env.get_template("postgresql.conf.j2").render(**ctx))
        rendered.extend([f"{name}_nginx.conf", f"{name}_postgresql.conf"])
    digest = hashlib.sha256(f"{ts}:{','.join(rendered)}".encode()).hexdigest()
    with sqlite3.connect(str(DB), timeout=15.0) as conn:
        conn.execute("PRAGMA busy_timeout=15000;")
        conn.execute("CREATE TABLE IF NOT EXISTS jinja2_render_log (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, files INTEGER, sha256 TEXT)")
        conn.execute("INSERT INTO jinja2_render_log (ts, files, sha256) VALUES (?, ?, ?)", (ts, len(rendered), digest))
    return {"status": "RENDERED", "files": rendered, "sha256": digest[:16]}

if __name__ == "__main__":
    print(json.dumps(render_all_previews(), indent=2))
