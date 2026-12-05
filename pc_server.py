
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
import http.server, json, time
from pathlib import Path
import pc_core, dock_widget, port_proxy, auth_guard

PORT = 8152
UI_PATH = Path.home() / "live-command-center" / "pc_ui.html"

class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a): return
    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        if self.path == "/api/vision":
            VISION_TELEMETRY["active"] = (_vtime.time() - VISION_TELEMETRY["last_update"] <= 5)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(VISION_TELEMETRY).encode())
            return
        if not auth_guard.is_authorized(self):
            self._send(200, auth_guard.LOGIN_HTML, "text/html; charset=utf-8")
            return
        if self.path.startswith("/p/"):
            port_proxy.forward_request(self, "GET")
            return
        if self.path in ("/", "/pc", "/cockpit"):
            self._send(200, UI_PATH.read_text("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/dock.js"):
            js = dock_widget.render_dock_js(pc_core.probe_nodes())
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(js.encode("utf-8"))))
            self.end_headers()
            self.wfile.write(js.encode("utf-8"))
        elif self.path == "/api/status":
            m = pc_core.get_metrics()
            alerts, th = pc_core.check_alerts(m["load"], m["mem"], m["on"])
            with pc_core.LOCK: st = json.loads(json.dumps(pc_core.STATE))
            self._send(200, {"ok": True, "status": "ONLINE", "vision": {**VISION_TELEMETRY, "active": (_vtime.time() - VISION_TELEMETRY["last_update"] <= 5)}, "nodes": m["nodes"], "on": m["on"], "load": m["load"], "mem": m["mem"], "telemetry": m["telemetry"], "alerts": alerts, "thresholds": th, "forensic": pc_core.get_forensic_audit(), "snap_interval": pc_core.STATE.get("snap_interval_min", 30), "state": st})
        else:
            self._send(404, {"ok": False})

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
        if self.path == "/api/auth":
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
            if str(data.get("pin", "")) == auth_guard.CFG["pin"]:
                tok = auth_guard.make_token()
                body = json.dumps({"ok": True}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Set-Cookie", "astra_tok=" + tok + "; Path=/; Max-Age=2592000; SameSite=Lax")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._send(401, {"ok": False})
            return
        if not auth_guard.is_authorized(self):
            self._send(401, {"ok": False, "error": "Unauthorized"})
            return
        if self.path.startswith("/p/"):
            port_proxy.forward_request(self, "POST")
            return
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
        if self.path == "/api/run":
            self._send(200, pc_core.run_wf(data.get("id", "")))
        elif self.path == "/api/run_all":
            with pc_core.LOCK: ids = [w["id"] for w in pc_core.STATE["workflows"]]
            for i in ids: pc_core.run_wf(i)
            self._send(200, {"ok": True})
        elif self.path == "/api/console":
            code, out = pc_core.run_cmd(data.get("cmd", ""))
            self._send(200, {"ok": True, "code": code, "output": out})
        elif self.path == "/api/thresholds":
            with pc_core.LOCK:
                th = pc_core.STATE.setdefault("thresholds", dict(pc_core.DEFAULT_THRESHOLDS))
                if "max_load" in data: th["max_load"] = float(data["max_load"])
                if "max_mem" in data: th["max_mem"] = float(data["max_mem"])
                if "min_nodes" in data: th["min_nodes"] = int(data["min_nodes"])
                if "notify" in data: th["notify"] = bool(data["notify"])
                if "auto_heal" in data: th["auto_heal"] = bool(data["auto_heal"])
                pc_core.STATE["events"].insert(0, "[" + time.strftime("%H:%M:%S") + "] THRESHOLDS SAVED")
                pc_core.save_state(pc_core.STATE)
            self._send(200, {"ok": True})
        elif self.path == "/api/add":
            name, cmd = data.get("name", "").strip(), data.get("cmd", "").strip()
            if name and cmd:
                with pc_core.LOCK:
                    pc_core.STATE["workflows"].append({"id": "wf-" + str(int(time.time()*1000)), "name": name, "cmd": cmd, "status": "READY", "last_run": "NEVER", "output": "Standing by"})
                    pc_core.save_state(pc_core.STATE)
            self._send(200, {"ok": True})
        elif self.path == "/api/port/add":
            name, target = data.get("name", "").strip().upper(), data.get("target", "").strip()
            expect = data.get("expect", "").strip()
            path = ""
            if "/" in target:
                target, rest = target.split("/", 1)
                path = "/" + rest
            host, port = ("127.0.0.1", target) if ":" not in target else target.split(":", 1)
            if name and port.isdigit():
                with pc_core.LOCK:
                    pc_core.STATE.setdefault("ports", []).append({"id": "p-" + str(int(time.time()*1000)), "name": name, "host": host.strip() or "127.0.0.1", "port": int(port), "path": path, "expect": expect})
                    pc_core.save_state(pc_core.STATE)
            self._send(200, {"ok": True})
        elif self.path == "/api/port/del":
            pid = data.get("id", "")
            with pc_core.LOCK:
                pc_core.STATE["ports"] = [p for p in pc_core.STATE.get("ports", []) if p.get("id") != pid]
                pc_core.save_state(pc_core.STATE)
            self._send(200, {"ok": True})

class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    with Server(("0.0.0.0", PORT), Handler) as s:
        print("[OK] PC Command Center v3 online on :" + str(PORT))
        s.serve_forever()
