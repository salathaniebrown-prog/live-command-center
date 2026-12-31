import os, time, xmlrpc.client

ONE_STATE = {
    "cluster": "OPENNEBULA-6.10-LTS // UBUNTU-24.04-GPU-CLOUD",
    "rpc_endpoint": os.environ.get("ONE_XMLRPC_URL", "http://127.0.0"),
    "one_auth": os.environ.get("ONE_AUTH_STR", "oneadmin:changeme"),
    "bridge_mode": "SIMULATED_READY",
    "daemons": {
        "oned_core": {"port": 2633, "status": "ACTIVE"},
        "sunstone_ui": {"port": 9869, "status": "ACTIVE"},
        "onegate_meta": {"port": 5030, "status": "ACTIVE"},
        "oneflow_scale": {"port": 2474, "status": "ACTIVE"}
    },
    "gpu_passthrough_pool": [
        {"host": "ubuntu-gpu-01", "gpu": "NVIDIA H100 80GB PCIe", "vfio": "BOUND", "vm_assigned": "astra-train-01"},
        {"host": "ubuntu-gpu-02", "gpu": "NVIDIA H100 80GB PCIe", "vfio": "READY", "vm_assigned": "unassigned"}
    ],
    "oneflow_services": [
        {"id": 101, "name": "astra-inference-tier", "roles": 3, "vms_running": 6, "state": "RUNNING"},
        {"id": 102, "name": "vsan-edge-gateway", "roles": 2, "vms_running": 4, "state": "RUNNING"}
    ]
}

def probe_live_xmlrpc():
    url = ONE_STATE["rpc_endpoint"]
    if "127.0.0.1" in url and not os.environ.get("ONE_XMLRPC_URL"):
        ONE_STATE["bridge_mode"] = "LOCAL_STAGED (Set Ubuntu IP to connect :2633)"
        return
    try:
        srv = xmlrpc.client.ServerProxy(url, allow_none=True)
        res = srv.one.system.version(ONE_STATE["one_auth"])
        if isinstance(res, list) and res[0]:
            ONE_STATE["bridge_mode"] = f"LIVE_XMLRPC_CONNECTED (v{res[1]})"
        else:
            ONE_STATE["bridge_mode"] = "AUTH_CHECK_PENDING"
    except Exception as e:
        ONE_STATE["bridge_mode"] = f"STAGED_OFFLINE ({type(e).__name__})"

def handle_one_rpc(method: str, params: dict):
    if method == "one.status":
        probe_live_xmlrpc()
        return {"ok": True, "ts": int(time.time()), **ONE_STATE}
    if method == "one.set_endpoint":
        url = params.get("rpc_endpoint", "").strip()
        auth = params.get("one_auth", "").strip()
        if url:
            ONE_STATE["rpc_endpoint"] = url
        if auth:
            ONE_STATE["one_auth"] = auth
        probe_live_xmlrpc()
        return {"ok": True, "rpc_endpoint": ONE_STATE["rpc_endpoint"], "bridge_mode": ONE_STATE["bridge_mode"]}
    if method == "one.flow_scale":
        svc_id = int(params.get("id", 101))
        delta = int(params.get("delta", 1))
        for svc in ONE_STATE["oneflow_services"]:
            if svc["id"] == svc_id:
                svc["vms_running"] = max(1, svc["vms_running"] + delta)
                return {"ok": True, "service": svc}
        return {"ok": False, "error": f"Unknown OneFlow service {svc_id}"}
    if method == "one.gpu_assign":
        host = params.get("host", "ubuntu-gpu-02")
        vm_name = params.get("vm_assigned", "astra-worker-02")
        for g in ONE_STATE["gpu_passthrough_pool"]:
            if g["host"] == host:
                if g["vm_assigned"] != "unassigned" and vm_name == "toggle":
                    g["vm_assigned"] = "unassigned"
                    g["vfio"] = "READY"
                else:
                    g["vm_assigned"] = "astra-worker-02" if vm_name == "toggle" else vm_name
                    g["vfio"] = "BOUND"
                return {"ok": True, "gpu": g}
        return {"ok": False, "error": f"Unknown GPU host {host}"}
    return None
