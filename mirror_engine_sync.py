import hashlib, os, shutil, time

SRC_DIR = os.path.expanduser("~/live-command-center")
DST_DIR = os.path.expanduser("~/astra-enterprise-core/mirror_live_cc")
TRACKED = (
    "pc_ui.html", "hud_8088_server.py", "nexus_ai_engine_8160.py",
    "nexus_core.py", "nexus_merge.py", "nexus_web_proxy.py",
    "cf_ingress_proxy_8170.py", "cf_edge_keepalive.py", "watchdog_cluster.py",
    "vision_nexus_bridge.py", "greensboro_env_ai_telemetry.py", "boot_all.sh"
)

MIRROR_STATE = {
    "status": "ARMED",
    "parity_pct": 100,
    "mirrored_files": 0,
    "last_sync": "INIT",
    "mirror_hash": "--"
}

def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]

def run_mirror_cycle():
    os.makedirs(DST_DIR, exist_ok=True)
    synced, total, hashes = 0, 0, []
    for fn in TRACKED:
        sp = os.path.join(SRC_DIR, fn)
        if not os.path.exists(sp):
            continue
        total += 1
        dp = os.path.join(DST_DIR, fn)
        sh = _sha(sp)
        if not os.path.exists(dp) or _sha(dp) != sh:
            shutil.copy2(sp, dp)
        synced += 1
        hashes.append(sh)
    digest = hashlib.blake2b("".join(hashes).encode(), digest_size=6).hexdigest().upper()
    MIRROR_STATE.update({
        "status": "LOCKED",
        "parity_pct": int((synced / max(1, total)) * 100),
        "mirrored_files": synced,
        "last_sync": time.strftime("%H:%M:%S"),
        "mirror_hash": digest
    })
    return MIRROR_STATE
# END MIRROR ENGINE
