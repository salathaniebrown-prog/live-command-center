import json, os, time, urllib.request

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
REPORT_OUT = os.path.join(BASE_DIR, "reports", "astra_v679_health_report.json")

def heal_full_mesh(discover_fn, probe_fn, heal_fn, force_all=False):
    hm = discover_fn()
    results = []
    for port in sorted(hm.keys()):
        if port == 8364:
            continue
        up, _ = probe_fn(port)
        if force_all or not up:
            ok, msg = heal_fn(port)
            results.append({"port": port, "action": "relaunched", "ok": ok, "msg": msg})
        else:
            results.append({"port": port, "action": "kept_online", "ok": True, "msg": "already_healthy"})
    return {"ok": True, "processed": len(results), "results": results, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

def build_health_report(snap, healer_stats):
    crypto = {"online": False}
    try:
        raw = urllib.request.urlopen("http://localhost:8372/api/crypto/status", timeout=1.5).read()
        crypto = json.loads(raw.decode("utf-8"))
    except Exception:
        pass
    report = {
        "report_version": "v679",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "online_ports": snap.get("online_ports", 0),
            "total_matrix": snap.get("total_matrix", 0),
            "wan_ready": snap.get("wan_ready", False),
            "auto_healer_sweeps": healer_stats.get("sweeps", 0),
            "heals_triggered": healer_stats.get("heals_triggered", 0),
        },
        "crypto_datalab_8370": crypto,
        "ports": snap.get("nodes", []),
    }
    os.makedirs(os.path.dirname(REPORT_OUT), exist_ok=True)
    with open(REPORT_OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report, REPORT_OUT
