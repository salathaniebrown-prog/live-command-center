#!/usr/bin/env python3
import os
import sys
import time
import json
import socket
import struct
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

ENDPOINT = os.getenv("MAVLINK_ENDPOINT", "udp:127.0.0.1:14550")
HTTP_PORT = int(os.getenv("BRIDGE_HTTP_PORT", "8170"))
STATE_FILE = os.path.expanduser("~/live-command-center/bridges/px4_telemetry.json")

STATE = {
    "status": "LISTENING",
    "endpoint": ENDPOINT,
    "packets_rx": 0,
    "heartbeats": 0,
    "sys_id": None,
    "comp_id": None,
    "last_msg_id": None,
    "last_seen": 0,
    "msg_counts": {}
}
LOCK = threading.Lock()

def parse_endpoint(ep):
    clean = ep.replace("udp:", "").replace("udpin:", "")
    host, port = clean.split(":")
    return ("0.0.0.0" if host in ("127.0.0.1", "localhost") else host, int(port))

def parse_mavlink_frame(data):
    if len(data) < 8:
        return None
    magic = data[0]
    if magic == 0xFE and len(data) >= 8:  # MAVLink v1
        length, seq, sys_id, comp_id, msg_id = struct.unpack("<BBBBB", data[1:6])
        return {"ver": 1, "sys_id": sys_id, "comp_id": comp_id, "msg_id": msg_id, "len": length}
    elif magic == 0xFD and len(data) >= 12:  # MAVLink v2
        length, incompat, compat, seq, sys_id, comp_id = struct.unpack("<BBBBBB", data[1:7])
        msg_id = data[7] | (data[8] << 8) | (data[9] << 16)
        return {"ver": 2, "sys_id": sys_id, "comp_id": comp_id, "msg_id": msg_id, "len": length}
    return None

def udp_listener():
    bind_ip, bind_port = parse_endpoint(ENDPOINT)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((bind_ip, bind_port))
    print(f"⚡ [MAVLINK V2] Native UDP spine bound on {bind_ip}:{bind_port}", flush=True)

    last_save = 0
    while True:
        data, addr = sock.recvfrom(4096)
        frame = parse_mavlink_frame(data)
        now = time.time()
        with LOCK:
            STATE["status"] = "ACTIVE"
            STATE["packets_rx"] += 1
            STATE["last_seen"] = int(now)
            if frame:
                STATE["sys_id"] = frame["sys_id"]
                STATE["comp_id"] = frame["comp_id"]
                STATE["last_msg_id"] = frame["msg_id"]
                mid = str(frame["msg_id"])
                STATE["msg_counts"][mid] = STATE["msg_counts"].get(mid, 0) + 1
                if frame["msg_id"] == 0:
                    STATE["heartbeats"] += 1
            if now - last_save >= 2.0:
                last_save = now
                try:
                    with open(STATE_FILE, "w") as f:
                        json.dump(STATE, f)
                except Exception:
                    pass

class TelemetryHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        with LOCK:
            payload = json.dumps(STATE).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

class ReusableHTTPServer(HTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    threading.Thread(target=udp_listener, daemon=True).start()
    print(f"🌐 [HUD TELEMETRY] Live JSON feed serving at http://127.0.0.1:{HTTP_PORT}", flush=True)
    ReusableHTTPServer(("0.0.0.0", HTTP_PORT), TelemetryHandler).serve_forever()
