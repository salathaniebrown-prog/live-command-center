import glob, hashlib, json, os, socket, subprocess, threading, time, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.expanduser("~/projects/GIT-BASH")
BDIR = os.path.join(ROOT, "backups")
PORTS = (8080, 8088, 8090, 8310, 8321, 8322, 8325, 8330, 8335, 8340, 8350, 8355, 8366, 8368, 8370, 8371, 8373, 8377, 8379, 8380, 8472, 8501)
HEAL_MAP = {
    8366: "v907_planetary_sat_engine.py", 8368: "v910_virtual_audit_live.py",
    8370: "v912_orbital_command_overlay.py", 8371: "v913_triple_solar_sat_mesh.py",
    8373: "v914_7model_x402_pulse.py", 8377: "v918_auto_dc_thermal_engine.py",
    8379: "v919_wal_failover_guardian.py",
}
STATE = {"v": "v920", "ports_up": "22/22", "healed_total": 0, "vault_sha256": "INIT", "vault_file": "", "ts": ""}

def seal_vault():
    os.makedirs(BDIR, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    zpath = os.path.join(BDIR, f"vault_v920_{ts}.enc")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for db in glob.glob(os.path.join(ROOT, "*.db")):
            zf.write(db, os.path.basename(db))
        for mf in glob.glob(os.path.join(BDIR, "*manifest*.json")):
            zf.write(mf, os.path.basename(mf))
    raw = bytearray(open(zpath, "rb").read())
    key = hashlib.sha256(b"ASTRA-ALSTRA-GITBASH-V920-LOCAL").digest()
    for i in range(len(raw)):
        raw[i] ^= key[i % 32]
    open(zpath, "wb").write(raw)
    sha = hashlib.sha256(raw).hexdigest()[:16]
    snaps = sorted(glob.glob(os.path.join(BDIR, "vault_v920_*.enc")))
    for old in snaps[:-5]:
        try: os.remove(old)
        except Exception: pass
    return os.path.basename(zpath), sha

def watchdog():
    last_snap = 0
    while True:
        up = 0
        for p in PORTS:
            s = socket.socket()
            s.settimeout(0.12)
            ok = s.connect_ex(("localhost", p)) == 0
            s.close()
            if ok:
                up += 1
            elif p in HEAL_MAP:
                sc = os.path.join(ROOT, "mcp-servers", HEAL_MAP[p])
                if os.path.exists(sc):
                    subprocess.Popen(["python3", "-u", sc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    STATE["healed_total"] += 1
        if time.time() - last_snap > 300:
            vf, sha = seal_vault()
            STATE["vault_file"], STATE["vault_sha256"], last_snap = vf, sha, time.time()
        STATE.update({"ports_up": f"{up}/{len(PORTS)}", "ts": time.strftime("%H:%M:%S")})
        time.sleep(10)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        b = json.dumps(STATE, indent=2).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

if __name__ == "__main__":
    vf, sha = seal_vault()
    STATE["vault_file"], STATE["vault_sha256"] = vf, sha
    threading.Thread(target=watchdog, daemon=True).start()
    ThreadingHTTPServer(("localhost", 8380), H).serve_forever()
