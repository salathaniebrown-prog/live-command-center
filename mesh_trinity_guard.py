import os, json, socket, threading
from mesh_hmac_verify import verify_packet

BASE_DIR = os.path.expanduser("~/live-command-center")
VERIFIED_STATE = os.path.join(BASE_DIR, "state", "trinity_verified_frame.json")
TRINITY_UDP_PORT = 8099

def _udp_hmac_listener():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", TRINITY_UDP_PORT))
    while True:
        try:
            raw, _ = sock.recvfrom(8192)
            ok, data = verify_packet(raw.decode("utf-8", errors="ignore"))
            if not ok:
                continue
            tmp = VERIFIED_STATE + ".tmp"
            with open(tmp, "w") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(tmp, VERIFIED_STATE)
        except Exception:
            pass

def start_trinity_hmac_guard():
    t = threading.Thread(target=_udp_hmac_listener, daemon=True)
    t.start()
    return t
