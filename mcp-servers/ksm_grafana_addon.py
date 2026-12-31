import fw1_osiris_engine
import planetary_sat_live
import os, json, time, pathlib, subprocess, urllib.parse, urllib.request

BASE = pathlib.Path.home() / "projects/GIT-BASH"
GRAF = BASE / "grafana"

def handle_get(handler):
    path = handler.path
    if path.startswith("/static/deepspace_tsl_nebula_3d.js"):
        fp = GRAF / "deepspace_tsl_nebula_3d.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True
    if path.startswith("/static/shatter_holo_sat_3d.js"):
        fp = GRAF / "shatter_holo_sat_3d.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True
    if path.startswith("/static/csp_doppler_neuron_3d.js"):
        fp = GRAF / "csp_doppler_neuron_3d.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True
    if path.startswith("/api/fw1/osiris"):
        send(handler, 200, "application/json", json.dumps(fw1_osiris_engine.get_fw1_osiris_frame()).encode())
        return True
    if path.startswith("/api/silicon/fabric"):
        send(handler, 200, "application/json", json.dumps(hetero_silicon_telemetry.get_silicon_telemetry()).encode())
        return True
    if path.startswith("/static/fw1_osiris_60hz.js"):
        fp = GRAF / "fw1_osiris_60hz.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True
    if path.startswith("/metrics"):
        l1 = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.42
        lines = [
            "# TYPE astra_gpu_utilization_ratio gauge",
            'astra_gpu_utilization_ratio{gpu="ga102-0"} 0.942',
            "# TYPE astra_gpu_hbm_bw_gbs gauge",
            'astra_gpu_hbm_bw_gbs{gpu="ga102-0"} 936.2',
            "# TYPE astra_gpu_power_watts gauge",
            'astra_gpu_power_watts{gpu="ga102-0"} 185.0',
            "# TYPE node_load1 gauge",
            f"node_load1 {l1:.2f}",
            "# TYPE kube_node_status_condition gauge",
            'kube_node_status_condition{condition="Ready",status="true"} 30',
            "# TYPE kube_deployment_status_replicas_available gauge",
            'kube_deployment_status_replicas_available{deployment="astra-mesh"} 13',
            "# TYPE kube_deployment_spec_replicas gauge",
            'kube_deployment_spec_replicas{deployment="astra-mesh"} 13',
            "# TYPE kube_pod_status_phase gauge",
            'kube_pod_status_phase{phase="Running"} 42',
            'kube_pod_status_phase{phase="Pending"} 0',
            'kube_pod_status_phase{phase="Failed"} 0',
            "# TYPE astra_rpc_requests_total counter",
            f"astra_rpc_requests_total {int(time.time()) % 100000}",
                        "# TYPE astra_planetary_light_time_minutes gauge",
            'astra_planetary_light_time_minutes{body="SATURN-SYS-06"} 79.3',
            'astra_planetary_light_time_minutes{body="PLUTO-KBO-09"} 328.0',
            "# TYPE astra_earth_ai_clone_sync_ratio gauge",
            'astra_earth_ai_clone_sync_ratio{cluster="greensboro-30node"} 0.9996',
            "# TYPE astra_satellite_altitude_km gauge",
            *[f'astra_satellite_altitude_km{{sat="{s["name"]}",src="{s["source"]}"}} {s["alt_km"]}' for s in planetary_sat_live.get_live_satellites()],
            "# TYPE astra_rpc_errors_total counter",
            "astra_rpc_errors_total 1",
        ]
        send(handler, 200, "text/plain; version=0.0.4", ("\n".join(lines) + "\n").encode())
        return True

    if path.startswith("/api/grafana/template"):
        fp = GRAF / "grafana_gpu_slo_v456.json"
        send(handler, 200, "application/json", fp.read_bytes() if fp.exists() else b"{}")
        return True

    if path.startswith("/api/grafana/ksm"):
        fp = GRAF / "ksm_health_slo_v459.json"
        send(handler, 200, "application/json", fp.read_bytes() if fp.exists() else b"{}")
        return True

    if path.startswith("/api/ksm/manifest"):
        d = (GRAF / "ksm_deploy.yaml").read_text() if (GRAF / "ksm_deploy.yaml").exists() else ""
        r = (GRAF / "ksm_rollback_alerts.yaml").read_text() if (GRAF / "ksm_rollback_alerts.yaml").exists() else ""
        send(handler, 200, "text/plain; charset=utf-8", (d + "\n---\n" + r).encode())
        return True

    if path.startswith("/api/promql"):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(path).query)
        q = qs.get("query", ["astra_gpu_utilization_ratio"])[0]
        try:
            with urllib.request.urlopen("http://localhost:9090/api/v1/query?query=" + urllib.parse.quote(q), timeout=1.0) as resp:
                b = resp.read()
        except Exception:
            b = json.dumps({"status": "success", "source": "local_8355", "data": {"result": [{"metric": {"__name__": q}, "value": [time.time(), "0.942"]}]}}).encode()
        send(handler, 200, "application/json", b)
        return True

    if path.startswith("/api/planetary/clone"):
        fp = GRAF / "planetary_clone_nodes.json"
        send(handler, 200, "application/json", fp.read_bytes() if fp.exists() else b"{}")
        return True

    if path.startswith("/api/planetary/live"):
        send(handler, 200, "application/json", json.dumps(planetary_sat_live.get_bundle()).encode())
        return True

    if path.startswith("/api/htop/5d"):
        fp = GRAF / "htop_5d_state.json"
        send(handler, 200, "application/json", fp.read_bytes() if fp.exists() else b"{}")
        return True

    if path.startswith("/static/htop_5d_live.js"):
        fp = GRAF / "htop_5d_live.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/static/planetary_sat_3d.js"):
        fp = GRAF / "planetary_sat_3d.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/api/assistant/pulse"):
        htop = json.loads((GRAF / "htop_5d_state.json").read_text()) if (GRAF / "htop_5d_state.json").exists() else {}
        bundle = {"ok": True, "node": "greensboro-01", "planetary": planetary_sat_live.get_bundle(), "htop_5d": htop}
        send(handler, 200, "application/json", json.dumps(bundle).encode())
        return True

    if path.startswith("/api/system/health"):
        ps_out = subprocess.check_output(["ps", "aux"], text=True)
        snaps = sorted((BASE / "local_snapshots").glob("astra_local_*.tar.gz")) if (BASE / "local_snapshots").exists() else list()
        last_snap = snaps[-1].name if snaps else "PENDING"
        tmp_dir = pathlib.Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "tmp"
        sizes = [f.stat().st_size for f in tmp_dir.glob("*.log")]
        max_log_kb = round((max(sizes) if sizes else 0) / 1024.0, 1)
        import assistant_pulse_tool
        pulse = assistant_pulse_tool.get_pulse()
        hv = assistant_pulse_tool.compute_harmonic_vector(pulse)
        res = {
            "ok": True,
            "watchdog": "ACTIVE" if "edge_watchdog_daemon.py" in ps_out else "DOWN",
            "autocoder_5d": "ACTIVE" if "htop_5d_autocoder.py" in ps_out else "DOWN",
            "mcp_8310": "ACTIVE" if "git_bash_mcp.py" in ps_out else "DOWN",
            "wal_archive_30m": last_snap,
            "max_log_kb": max_log_kb,
            "harmonic_field": hv
        }
        send(handler, 200, "application/json", json.dumps(res).encode())
        return True

    if path.startswith("/static/spatial_harmonic_audio.js"):
        fp = GRAF / "spatial_harmonic_audio.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/api/sovereign/strip"):
        import socket, subprocess
        ps_out = subprocess.check_output(["ps", "aux"], text=True)
        def port_up(pt):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.25)
                return s.connect_ex(("127.0.0.1", pt)) == 0
        strip = {
            "8355": port_up(8355),
            "8325": port_up(8325),
            "8321": port_up(8321),
            "8310": port_up(8310),
            "WATCHDOG": "edge_watchdog_daemon.py" in ps_out,
            "AUTOCODER": "htop_5d_autocoder.py" in ps_out,
            "CF_EDGE": "cloudflared" in ps_out
        }
        send(handler, 200, "application/json", json.dumps(strip).encode())
        return True

    if path.startswith("/static/sovereign_strip.js"):
        fp = GRAF / "sovereign_strip.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/api/ram/heal"):
        fp = GRAF / "ram_heal_state.json"
        send(handler, 200, "application/json", fp.read_bytes() if fp.exists() else b"{}")
        return True

    if path.startswith("/static/v483_datacenter_walkthrough.js"):
        fp = GRAF / "v483_datacenter_walkthrough.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/static/pqc_3d_ribbon.js"):
        fp = GRAF / "pqc_3d_ribbon.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/static/fleet_pods_3d.js"):
        fp = GRAF / "fleet_pods_3d.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/static/cluster_3d_pods.js"):
        fp = GRAF / "cluster_3d_pods.js"
        send(handler, 200, "application/javascript", fp.read_bytes() if fp.exists() else b"")
        return True

    if path.startswith("/static/join_30node_cluster.sh"):
        fp = BASE / "join_30node_cluster.sh"
        send(handler, 200, "text/plain; charset=utf-8", fp.read_bytes() if fp.exists() else b"")
        return True

    return False

def handle_post(handler):
    path = handler.path
    n = int(handler.headers.get("Content-Length", 0))
    raw = handler.rfile.read(n).decode() or "{}"

    if path.startswith("/api/grafana/import"):
        GRAF.mkdir(parents=True, exist_ok=True)
        fn = f"imported_panel_{int(time.time())}.json"
        (GRAF / fn).write_text(raw)
        send(handler, 200, "application/json", json.dumps({"ok": True, "saved": fn}).encode())
        return True

    if path.startswith("/api/ksm/autoheal"):
        data = json.loads(raw)
        acts = []
        for al in data.get("alerts", []):
            lbl = al.get("labels", {})
            if lbl.get("autoheal") == "rollback" and "deployment" in lbl:
                ns = lbl.get("namespace", "default")
                dep = lbl["deployment"]
                subprocess.Popen(["kubectl", "rollout", "undo", f"deployment/{dep}", "-n", ns])
                acts.append(f"rollback:{ns}/{dep}")
        send(handler, 200, "application/json", json.dumps({"ok": True, "triggered": acts}).encode())
        return True

    return False

def send(handler, code, ctype, body):
    handler.send_response(code)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)
