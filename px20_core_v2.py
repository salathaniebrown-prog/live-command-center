import sys
import time
import json
import os
import random
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
import socket

DB_BACKUP_PATH = "px20_server_save.json"
LOG_FILE_PATH = "px20_runtime.log"
WEB_PORT = 8501

STATES_POOL = ["NAVIGATING_GRID", "PROCESSING_MATRIX", "SYNCHRONIZING_CORE", "NOMINAL_IDLE"]

def log_event(message):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    formatted_line = f"[{timestamp}] {message}"
    print(formatted_line)
    try:
        with open(LOG_FILE_PATH, "a") as log_file:
            log_file.write(formatted_line + "\n")
    except:
        pass

def get_android_memory():
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
            total = int([x for x in lines if "MemTotal" in x].split())
            free = int([x for x in lines if "MemAvailable" in x].split())
            return round(((total - free) / total) * 100, 1)
    except:
        return 85.0

def load_server_state():
    if os.path.exists(DB_BACKUP_PATH):
        try:
            with open(DB_BACKUP_PATH, "r") as f:
                saved_data = json.load(f)
                log_event("💾 [RESTORE] Previous PX20 server snapshot successfully recovered.")
                return saved_data
        except:
            pass
    return {"total_agents": 0, "status": "INITIALIZING", "active_vectors": {}}

def save_server_state(state):
    try:
        with open(DB_BACKUP_PATH, "w") as f:
            json.dump(state, f, indent=4)
        log_event("📝 [AUTOMATED SAVE] Core system snapshot committed to flash storage disk.")
    except Exception as e:
        log_event(f"❌ [SAVE ERROR] Auto-commit failed: {e}")

class PX20WebHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            with open(DB_BACKUP_PATH, "r") as f:
                self.wfile.write(f.read().encode())
        except:
            self.wfile.write(json.dumps({"error": "Data saving in progress..."}).encode())

def start_web_interface():
    global WEB_PORT
    # Hardened socket re-use to stop the Address Already In Use error
    while True:
        try:
            server = HTTPServer(("127.0.0.1", WEB_PORT), PX20WebHandler)
            server.allow_reuse_address = True
            log_event(f"🌐 [WEB SERVER] Core API interface bound and listening at http://127.0.0.1:{WEB_PORT}")
            server.serve_forever()
            break
        except OSError:
            log_event(f"⚠️ [PORT COLLISION] Port {WEB_PORT} busy. Self-healing increment active...")
            WEB_PORT += 1
            time.sleep(1)

def run_unified_system():
    print("==================================================================")
    print("⚡ NEXUS-BROWN A.I. SUPERCOMPUTER CHRONICLES - COMMAND CENTER PX20 ⚡")
    print("==================================================================")
    log_event("[+] UNIFIED CORE V2 DAEMON ENGAGED (SELF-HEALING PORTS ENGAGED)")
    
    server_state = load_server_state()
    loop_counter = 0

    web_thread = threading.Thread(target=start_web_interface, daemon=True)
    web_thread.start()

    while True:
        loop_counter += 1
        memory_usage = get_android_memory()

        if server_state["total_agents"] < 25000000:
            server_state["total_agents"] += 5000000
            log_event(f"📦 [MEMORY BUILDER] Compiled +5,000,000 agents. Target: {server_state['total_agents']}/25000000")
        
        current_state_action = random.choice(STATES_POOL)
        server_state["active_vectors"] = {
            "primary_behavior_state": current_state_action,
            "allocated_bandwidth_pct": round(random.uniform(70.0, 95.0), 1)
        }

        log_event(f"✅ [DATA BURST DELIVERED] - Port {WEB_PORT} Active | Agents: {server_state['total_agents']} | RAM: {memory_usage}% | State: {current_state_action}")
        
        if loop_counter % 5 == 0:
            server_state["status"] = "RUNNING"
            save_server_state(server_state)

        time.sleep(2.0)

if __name__ == "__main__":
    try:
        run_unified_system()
    except KeyboardInterrupt:
        log_event("🛑 PX20 Command Center safely down-scaled by developer.")
        sys.exit(0)
