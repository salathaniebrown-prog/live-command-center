import os, json, math, time, hashlib

DS_NODES = ("gso-edge-01", "dc-astra-02", "sf-alstra-03", "tyo-hydro-04")
CLONE_TARGETS = (
    {"planet": "Kepler-452b", "esi": 0.94, "o2_pct": 20.8, "mag_gauss": 0.48, "stage": "BIOSPHERE_SEEDING"},
    {"planet": "TRAPPIST-1e", "esi": 0.91, "o2_pct": 19.6, "mag_gauss": 0.42, "stage": "ATMO_N2_O2_LOCK"},
    {"planet": "TOI-700-d", "esi": 0.89, "o2_pct": 18.9, "mag_gauss": 0.39, "stage": "OCEAN_SALINITY_SYNC"},
    {"planet": "Proxima-b", "esi": 0.86, "o2_pct": 17.4, "mag_gauss": 0.55, "stage": "MAGNETO_SHIELD_ACTIVE"}
)

def build_otel_earth_state():
    t = time.time()
    daemonsets = []
    for i, node in enumerate(DS_NODES):
        uid = hashlib.sha256(f"ds:{node}".encode()).hexdigest()[:12]
        daemonsets.append({
            "k8s.daemonset.name": "astra-otel-collector",
            "k8s.node.name": node,
            "k8s.namespace.name": "astra-telemetry",
            "k8s.pod.name": f"astra-otel-ds-{uid[:5]}",
            "cpu_millicores": 18 + (i * 4),
            "spans_s": round(1420 + 180 * math.sin(t + i), 1)
        })
    traces = []
    for k in range(6):
        tid = hashlib.sha256(f"trace:{int(t)}:{k}".encode()).hexdigest()[:16]
        lat_ms = round(4.2 + abs(math.sin(t * 0.9 + k)) * 38.0, 2)
        kept = lat_ms > 18.0 or k == 0
        traces.append({
            "trace_id": tid,
            "span": f"gitcurls->ubo->exo-{k}",
            "latency_ms": lat_ms,
            "tail_policy": "KEEP_ANOMALY" if lat_ms > 18.0 else ("KEEP_ROOT" if k == 0 else "SAMPLE_10PCT"),
            "retained": kept
        })
    clones = []
    for idx, c in enumerate(CLONE_TARGETS):
        prog = round(min(99.9, 72.0 + idx * 4.5 + 3.2 * math.sin(t * 0.2 + idx)), 2)
        clones.append({
            "planet": c["planet"], "earth_similarity_idx": c["esi"],
            "o2_pct": c["o2_pct"], "mag_gauss": c["mag_gauss"],
            "stage": c["stage"], "clone_sync_pct": prog,
            "sat_driver": f"NASA-AUTONAV-0{idx+1}"
        })
    return {
        "port": 8415,
        "otel_pipeline": "DAEMONSET + K8SATTRIBUTES + TAIL_SAMPLING",
        "daemonsets": daemonsets,
        "tail_traces": traces,
        "earth_clones": clones
    }
