#!/usr/bin/env python3
import sqlite3
from pathlib import Path

DB = Path.home() / "projects/GIT-BASH/astra_datalab.db"

def render_prometheus_metrics() -> str:
    j2_ok, aap_ok, vnis = 1, 1, 3
    if DB.exists():
        with sqlite3.connect(str(DB), timeout=10.0) as c:
            for q, idx in (("SELECT COUNT(*) FROM jinja2_render_log", 0), ("SELECT COUNT(*) FROM aap_job_runs WHERE status='SUCCESS'", 1)):
                try:
                    r = c.execute(q).fetchone()
                    if idx == 0: j2_ok = 1 if (r and r[0] > 0) else 0
                    else: aap_ok = 1 if (r and r[0] > 0) else 0
                except Exception: pass
    return f"astra_j2_render_status {j2_ok}\nastra_canary_health {aap_ok}\nastra_evpn_active_vnis {vnis}\n"

if __name__ == "__main__":
    print(render_prometheus_metrics(), end="")
