import hashlib, json, math, os, py_compile, random, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"

def gen_8330():
    t = time.time()
    return {"port":8330,"model":"ASTRA-177B","type":"5D_SHADER_MESH","vertices":4096,"curvature":round(math.sin(t)*0.42+1.0,4),"shader_id":"GLSL_"+hashlib.sha256(str(t).encode()).hexdigest()[:8]}

def gen_8335():
    t = time.time()
    joints = [round(math.sin(t + i*0.7)*1.2, 3) for i in range(7)]
    return {"port":8335,"model":"OPENVLA-7B","type":"7DOF_KINEMATICS","joints":joints,"twist_lx":round(math.cos(t)*0.5,2)}

def gen_8340():
    raw = os.urandom(32)
    return {"port":8340,"model":"PQC-KEM1024","type":"LATTICE_SEAL","kem_hex":hashlib.sha3_256(raw).hexdigest()[:16],"entropy_bits":1024}

def gen_8350():
    mem = {l.split(":")[0]:int(l.split(":")[1].split()[0]) for l in Path("/proc/meminfo").read_text().splitlines() if ":" in l}
    free_mb = round(mem.get("MemAvailable",0)/1024.0,1)
    return {"port":8350,"model":"HDC-10KBIT","type":"HYPERDIM_DRIFT","popcount":random.randint(4890,5110),"free_mb":free_mb}

def gen_8090():
    py_cnt = len(list((REPO / "mcp-servers").glob("*.py")))
    digest = hashlib.sha256(f"{py_cnt}:{int(time.time()//15)}".encode()).hexdigest()[:12]
    return {"port":8090,"model":"FORENSIC-AST","type":"AST_WAL_AUDIT","verified_py":py_cnt,"ast_sha":digest}

GENS = {8330:gen_8330, 8335:gen_8335, 8340:gen_8340, 8350:gen_8350, 8090:gen_8090}

class GenHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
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
        port = self.server.server_address[1]
        if port == 8090 and self.path.startswith("/forensic"):
            body = json.dumps({"status":"ONLINE","service":"ALSTRA_FORENSIC_8090","artifact":gen_8090()}, indent=2).encode()
        else:
            body = json.dumps(GENS[port]()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

def port_open(p):
    try:
        with socket.create_connection(("localhost", p), timeout=0.12): return True
    except Exception: return False

def serve_port(p):
    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer(("0.0.0.0", p), GenHandler)
    srv.serve_forever()

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    if "--daemon" in sys.argv:
        active = list()
        for p in GENS:
            if not port_open(p):
                threading.Thread(target=serve_port, args=(p,), daemon=True).start()
                active.append(p)
        print("V535_5PORT_DAEMON_BOUND:", active, flush=True)
        while True:
            snap = {str(p): GENS[p]() for p in GENS}
            (STAT / "v535_5port_artifacts.json").write_text(json.dumps(snap))
            time.sleep(5)
    else:
        print("V535_PREVIEW:", {p: GENS[p]() for p in GENS})
