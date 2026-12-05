from causal_blackbox import record_frame, get_timeline

# === ALSTRA VISION TELEMETRY STATE ===
import time as _vtime
VISION_TELEMETRY = {
    "active": False,
    "fps": 0,
    "latency_ms": 0,
    "detections": [],
    "last_update": 0
}

#!/usr/bin/env python3
import glob, hashlib, http.server, json, os, socket, socketserver, subprocess, threading, time, urllib.parse, urllib.request
from nexus_core import STATE, update_feeds, FEED_TS, check_drift
from nexus_merge import merge_snippet
from nexus_web_proxy import web_suggest, web_search, web_pull
from greensboro_env_ai_telemetry import ENV_AI_STATE
from mirror_engine_sync import MIRROR_STATE, run_mirror_cycle

def _slim_blackbox_frames(frames):
    if not frames or not isinstance(frames, list):
        return frames
    keep = {"ts", "t", "time", "sat", "sky", "bus_v", "cpu", "gpu", "ram", "fps", "latency"}
    out = []
    last_idx = len(frames) - 1
    for i, f in enumerate(frames):
        if i == last_idx or not isinstance(f, dict):
            out.append(f)
        else:
            out.append({k: v for k, v in f.items() if k in keep})
    return out


PORT = 8160
ROOT = os.path.expanduser("~/live-command-center")

def probe_cluster():
    res = {}
    for pt in (8088, 8090, 8099, 8152, 8160, 8170):
        with socket.socket() as s:
            s.settimeout(0.2)
            res[str(pt)] = (s.connect_ex(("127.0.0.1", pt)) == 0)
    return res

def scan_api_endpoints():
    targets = (("CORE-8088",8088,"/"),("NEXUS-8090",8090,"/"),("JET-8095",8095,"/"),("BRAIN-8099",8099,"/"),("GAME-8150",8150,"/"),("HUD-8152",8152,"/"),("AVATAR-8156",8156,"/"),("AI-8160",8160,"/api/nexus"),("INGRESS-8170",8170,"/tunnel"))
    rows = []
    for name, pt, route in targets:
        t0 = time.time()
        try:
            r = urllib.request.urlopen("http://" + "127.0.0.1" + ":" + str(pt) + route, timeout=0.35)
            rows.append({"name": name, "port": pt, "code": r.status, "ms": round((time.time()-t0)*1000, 1), "up": True})
        except Exception:
            rows.append({"name": name, "port": pt, "code": 0, "ms": -1, "up": False})
    return rows

def loops():
    n = 0
    while True:
        try:
            with open("/proc/loadavg") as f: STATE["domains"]["ground"]["cpu_load"] = float(f.read().split()[0])
            with open("/proc/net/tcp") as f: STATE["cyber"]["active_sockets"] = max(0, len(f.readlines()) - 1)
        except Exception: pass
        if n % 2 == 0:
            record_frame(STATE["domains"], STATE["cyber"], STATE["vision"], read_twin_flight(), MIRROR_STATE, STATE["contextual"].get("last_merge", "Ready"))
        if n % 15 == 0:
            threading.Thread(target=update_feeds, daemon=True).start()
            threading.Thread(target=run_mirror_cycle, daemon=True).start()
        n += 1
        time.sleep(2)

class Handler(http.server.BaseHTTPRequestHandler):
    def _j(self, code, obj):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())
    def do_OPTIONS(self): self._j(200, {"ok": True})
    def do_GET(self):
        if self.path == "/api/vision":
            VISION_TELEMETRY["active"] = (_vtime.time() - VISION_TELEMETRY["last_update"] <= 5)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(VISION_TELEMETRY).encode())
            return
        p = self.path
        if p == "/api/vision":
            vis = STATE["vision"]
            if time.time() - vis.get("last_frame_ts", time.time()) > 5:
                vis["active"] = False
            return self._j(200, vis)
        if p == "/api/nexus":
            STATE["cyber"]["causal_seal"] = hashlib.blake2b(json.dumps(STATE["domains"], sort_keys=True).encode(), digest_size=6).hexdigest().upper()
            return self._j(200, STATE)
            if p == "/api/blackbox/export":
                lp = os.path.join(ROOT, "blackbox_ring.jsonl")
            raw = open(lp, "rb").read() if os.path.exists(lp) else b""
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Content-Disposition", "attachment; filename=astra_blackbox_chain.jsonl")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(raw)
            return
        if p == "/api/blackbox":
            return self._j(200, _slim_blackbox_frames(get_timeline(300)))
        if p == "/api/mirror": return self._j(200, {"ok": True, **MIRROR_STATE})
        if p == "/api/local-env": return self._j(200, {"ok": True, **ENV_AI_STATE})
        if p == "/api/cluster": return self._j(200, {"ports": probe_cluster()})
        if p == "/api/endpoints": return self._j(200, {"endpoints": scan_api_endpoints()})
        if p == "/api/edge":
            uf = os.path.join(ROOT, "cf_tunnel_url.txt")
            return self._j(200, {"cf_url": open(uf).read().strip() if os.path.exists(uf) else "SYNCING", "ports": probe_cluster()})
        if p == "/api/twin":
            try: return self._j(200, json.loads(urllib.request.urlopen("http://" + "127.0.0.1" + ":" + str(8152) + "/api/status", timeout=0.4).read().decode()))
            except Exception as e: return self._j(200, {"ok": False, "error": str(e)})
            if p == "/api/backups":
                bdir = os.path.expanduser("~/astra-backups")
            snaps = sorted([os.path.basename(f) for f in glob.glob(os.path.join(bdir, "live_command_center_*.tar.gz"))], reverse=True)
            return self._j(200, {"ok": True, "backups": snaps})
        if p == "/api/targets":
            files = sorted([os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "**/*"), recursive=True) if os.path.isfile(f) and f.endswith((".py",".sh",".js",".html"))])[:120]
            return self._j(200, {"targets": files})
        if p.startswith("/api/suggest?"): return self._j(200, {"suggestions": web_suggest(urllib.parse.parse_qs(p.split("?",1)[1]).get("q",[""])[0])})
        if p.startswith("/api/search?"): return self._j(200, {"results": web_search(urllib.parse.parse_qs(p.split("?",1)[1]).get("q",[""])[0])})
        if p.startswith("/api/fetch?"): return self._j(200, web_pull(urllib.parse.parse_qs(p.split("?",1)[1]).get("url",[""])[0]))
        self._j(404, {"error": "404"})
    def do_POST(self):
        if self.path == "/api/vision":
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode() or "{}")
            VISION_TELEMETRY.update({
                "active": bool(payload.get("active", True)),
                "fps": round(float(payload.get("fps", 0)), 1),
                "latency_ms": int(payload.get("latency_ms", 0)),
                "detections": payload.get("detections", []),
                "last_update": _vtime.time()
            })
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "vision": VISION_TELEMETRY}).encode())
            return
        p = self.path
        if p == "/api/vision":
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode() or "{}")
            STATE["vision"].update({
                "active": bool(body.get("active", True)),
                "fps": round(float(body.get("fps", 30.0)), 1),
                "latency_ms": int(body.get("latency_ms", 0)),
                "detections": body.get("detections", []),
                "last_frame_ts": time.time()
            })
            return self._j(200, {"ok": True, "vision": STATE["vision"]})
            if p == "/api/restore-backup":
                import tarfile
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode() or "{}")
            fname = os.path.basename(body.get("file", ""))
            bdir = os.path.expanduser("~/astra-backups")
            fpath = os.path.join(bdir, fname)
            if not fname or not os.path.exists(fpath):
                return self._j(404, {"ok": False, "error": "Snapshot not found"})
            home_dir = os.path.expanduser("~")
            with tarfile.open(fpath, "r:gz") as tf:
                safe_members = [m for m in tf.getmembers() if m.name.startswith("live-command-center/") and ".." not in m.name]
                tf.extractall(home_dir, members=safe_members)
            return self._j(200, {"ok": True, "restored": fname, "files": len(safe_members)})
        if p == "/api/backup":
            import tarfile
            bdir = os.path.expanduser("~/astra-backups")
            os.makedirs(bdir, exist_ok=True)
            fname = f"live_command_center_{time.strftime('%Y%m%d_%H%M%S')}.tar.gz"
            fpath = os.path.join(bdir, fname)
            with tarfile.open(fpath, "w:gz") as tf:
                tf.add(ROOT, arcname="live-command-center", filter=lambda ti: None if ("__pycache__" in ti.name or ti.name.endswith(".log")) else ti)
            old_snaps = sorted(glob.glob(os.path.join(bdir, "live_command_center_*.tar.gz")))
            for old in old_snaps[:-10]:
                try: os.remove(old)
                except Exception: pass
            kb = round(os.path.getsize(fpath) / 1024, 1)
            return self._j(200, {"ok": True, "file": fname, "size_kb": kb})
        if p == "/api/rotate-tunnel":
            subprocess.run(["pkill", "-f", "cloudflared"], check=False)
            uf = os.path.join(ROOT, "cf_tunnel_url.txt")
            if os.path.exists(uf): os.remove(uf)
            return self._j(200, {"ok": True, "status": "ROTATING_TUNNEL"})
        if p == "/api/mirror-now": return self._j(200, {"ok": True, **run_mirror_cycle()})
        if p == "/api/test-stall":
            FEED_TS["sky"] = 0; check_drift()
            return self._j(200, {"ok": True, "simulated_stall": "SKY"})
        if p == "/api/resync":
            update_feeds(); return self._j(200, {"ok": True, "state": STATE})
        if p == "/api/heal-all":
            subprocess.Popen(["bash", os.path.join(ROOT, "boot_all.sh")])
            return self._j(200, {"ok": True, "healed": ["boot_all.sh"], "ports": probe_cluster()})
        if p in ("/api/reverse-merge", "/api/vision-upgrade"):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode() or "{}")
            code = body.get("code") or body.get("ocr_text", "")
            ok, res = merge_snippet(code, body.get("mode", "merge"), body.get("target", ""))
            if ok: run_mirror_cycle()
            return self._j(200 if ok else 422, res)
        self._j(404, {"error": "404"})
    def log_message(self, *a): pass

threading.Thread(target=loops, daemon=True).start()
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as s:
    print("NEXUS 8160 + MIRROR ENGINE LIVE", flush=True)
    s.serve_forever()
# END 8160
