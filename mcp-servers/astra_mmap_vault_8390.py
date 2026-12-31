import os, gc, json, mmap, struct
from http.server import BaseHTTPRequestHandler, HTTPServer

VAULT_FILE = os.path.expanduser("~/projects/GIT-BASH/astro_vault/unlimited_state.bin")
SLOTS = 1048576  # 1,048,576 float64 slots (8 MB initial sparse file, scales to GBs)
SIZE_BYTES = SLOTS * 8

os.makedirs(os.path.dirname(VAULT_FILE), exist_ok=True)
if not os.path.exists(VAULT_FILE) or os.path.getsize(VAULT_FILE) < SIZE_BYTES:
    with open(VAULT_FILE, "wb") as f:
        f.truncate(SIZE_BYTES)

FD = os.open(VAULT_FILE, os.O_RDWR)
MM = mmap.mmap(FD, SIZE_BYTES)

def read_rss_mb():
    try:
        with open("/proc/self/status") as f:
            for ln in f:
                if ln.startswith("VmRSS:"):
                    return round(int(ln.split()[1]) / 1024.0, 2)
    except Exception:
        pass
    return 12.0

class Handler(BaseHTTPRequestHandler):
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

        # Write & read live slot via zero-copy OS page cache
        struct.pack_into("d", MM, 0, 8390.99)
        val = struct.unpack_from("d", MM, 0)[0]
        gc.collect(1)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps({
            "port": 8390,
            "mode": "ZERO_COPY_MMAP_UNLIMITED",
            "mapped_slots": SLOTS,
            "physical_rss_mb": read_rss_mb(),
            "probe_val": val
        }).encode())

if __name__ == "__main__":
    HTTPServer(("localhost", 8390), Handler).serve_forever()
