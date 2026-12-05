def _execute_run_all():
    import json, os, subprocess, time
    root = os.path.expanduser("~/live-command-center")
    mesh = json.load(open(f"{root}/state/astra_full_mesh.json"))
    started = []
    skip = {"cf_ingress_proxy_8170.py", "alstra_genius_brain_8099.py", "agentic_mesh_8119.py", "nexus_ai_engine_8160.py"}
    for wf in mesh.get("workflows", []):
        cmd = wf["cmd"]
        if any(s in cmd for s in skip):
            continue
        logf = os.path.join(os.environ.get("TMPDIR", f"{root}/state"), f"{wf['name'].lower()}.log")
        subprocess.Popen(cmd, shell=True, cwd=root, stdout=open(logf, "ab"), stderr=subprocess.STDOUT)
        started.append(wf["name"])
    entry = {"seq": int(time.time()), "event": "RUN_ALL", "count": len(started), "workflows": started[:10]}
    with open(f"{root}/state/persistent_ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return json.dumps({"ok": True, "launched": len(started), "names": started}).encode()

def _append_and_read_ledger():
    import json, os, time
    lf = os.path.expanduser("~/live-command-center/state/persistent_ledger.jsonl")
    t = json.loads(_get_live_telemetry().decode())
    entry = {"seq": int(time.time()), "up": t["nodes_up"], "total": t["nodes_total"], "load": t["load"], "ram": t["ram"], "active": t["active"]}
    with open(lf, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    lines = open(lf, encoding="utf-8").read().splitlines()[-8:]
    return json.dumps({"ok": True, "entries": [json.loads(x) for x in reversed(lines)]}).encode()


def _get_live_telemetry():
    import json, os, socket, urllib.request
    load = open("/proc/loadavg").read().split()[0] if os.path.exists("/proc/loadavg") else "0.00"
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if ":" in l} if os.path.exists("/proc/meminfo") else {}
    ram = f"{round((1 - m.get('MemAvailable', m.get('MemFree', 0)) / max(1, m.get('MemTotal', 1))) * 100)}%"
    mesh = json.load(open(os.path.expanduser("~/live-command-center/state/astra_full_mesh.json")))
    up, pmap = [], []
    for p in mesh["ports"]:
        on = False
        if p == 8099:
            try:
                req = urllib.request.Request("http://127.0.0", data=b'{"directive":"lightning-hud-ping"}', headers={"Content-Type": "application/json"})
                on = urllib.request.urlopen(req, timeout=0.25).status < 500
            except Exception: pass
        else:
            s = socket.socket(); s.settimeout(0.06)
            on = (s.connect_ex(("127.0.0.1", int(p))) == 0); s.close()
        if on: up.append(str(p))
        pmap.append({"port": p, "status": "ONLINE" if on else "OFFLINE"})
    return json.dumps({"ok": True, "nodes_up": len(up), "nodes_total": len(mesh["ports"]), "active": up, "port_map": pmap, "workflows": mesh["workflows"], "load": load, "ram": ram}).encode()

import collections, time
_REQ_TIMESTAMPS = collections.deque()
_TOTAL_REQS = 0
ROUTE_HITS = {"/hud": 0, "/core": 0, "/nexus": 0, "/brain": 0, "/twin": 0, "/api": 0}

def _record_hit():
    global _TOTAL_REQS
    now = time.time()
    _TOTAL_REQS += 1
    _REQ_TIMESTAMPS.append(now)
    while _REQ_TIMESTAMPS and (now - _REQ_TIMESTAMPS[0]) > 60.0:
        _REQ_TIMESTAMPS.popleft()

def _get_rpm():
    now = time.time()
    while _REQ_TIMESTAMPS and (now - _REQ_TIMESTAMPS[0]) > 60.0:
        _REQ_TIMESTAMPS.popleft()
    return len(_REQ_TIMESTAMPS), _TOTAL_REQS

#!/usr/bin/env python3
import http.server, socketserver, urllib.error, urllib.request

PORT = 8170
ROUTES = (
    ("/core",  8088, True),
    ("/nexus", 8090, True),
    ("/brain", 8099, True),
    ("/hud",   8088, True),
    ("/twin",  8152, True),
    ("/api",   8160, False),
)

class IngressProxy(http.server.BaseHTTPRequestHandler):
    def _proxy(self):
        path = self.path
        if path == "/traffic":
            rpm, total = _get_rpm()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(f'{{"ok":true,"rpm":{rpm},"total":{total}}}'.encode())
            return
        _record_hit()
        if path == "/tunnel":
            uf = "/data/data/com.termux/files/home/live-command-center/cf_tunnel_url.txt"
            u = open(uf).read().strip() if open(uf, "a+") else ""
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(f'{{"ok":true,"active_tunnel":"{u}","routes":["/hud","/core","/nexus","/brain","/api"]}}'.encode())
            return
        target_port, forward_path = 8088, path
        for prefix, pt, strip in ROUTES:
            if path == prefix or path.startswith(prefix + "/"):
                target_port = pt
                forward_path = (path[len(prefix):] or "/") if strip else path
                break
        url = "http://" + "127.0.0.1" + ":" + str(target_port) + forward_path
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length > 0 else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        req = urllib.request.Request(url, data=body, headers=hdrs, method=self.command)
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                data = r.read()
                self.send_response(r.status)
                for k, v in r.headers.items():
                    if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        except Exception as ex:
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(f'{{"ok":false,"upstream_port":{target_port},"error":"{ex}"}}'.encode())

    def do_GET(self):
        if self.path.startswith("/astra_mesh_ui.js"):
            b = open(os.path.expanduser("~/live-command-center/astra_mesh_ui.js"), "rb").read()
            self.send_response(200); self.send_header("Content-Type", "application/javascript"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith("/api/run-all"):
            b = _execute_run_all()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith("/api/ledger"):
            b = _append_and_read_ledger()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith("/api/telemetry"):
            body = _get_live_telemetry()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return self._proxy()
    def do_POST(self): self._proxy()
    def do_OPTIONS(self): self._proxy()
    def log_message(self, *a): pass

class ThreadedHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

with ThreadedHTTPServer(("127.0.0.1", PORT), IngressProxy) as httpd:
    print("UNIFIED CF INGRESS PROXY LIVE ON", PORT, flush=True)
    httpd.serve_forever()
# END INGRESS PROXY
