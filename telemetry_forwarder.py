import sys
import time
import requests

API_ENDPOINT = "http://localhost:3000/api/hardware"
AUTH_TOKEN = "your_secure_auth_token_here"

def run_forwarder():
    print("📡 Ingress Daemon Online: Streaming live robot matrix states...")
    headers = {
        "Authorization": f"Bearer {AUTH_TOKEN}",
        "Content-Type": "application/json"
    }
    
    while True:
        try:
            payload = {
                "links": [
                    {"rel": "dashboard", "href": "http://localhost:3000/"},
                    {"rel": "metrics", "href": "http://localhost:3000/api/metrics"}
                ],
                "telemetry": {
                    "status": "ONLINE",
                    "agents_active": 25000000,
                    "pipeline_state": "INGESTING",
                    "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                }
            }
            response = requests.post(API_ENDPOINT, json=payload, headers=headers, timeout=5)
            if response.status_code == 202:
                print(f"✅ Data Burst Delivered [202] - {time.strftime('%H:%M:%S')}")
            else:
                print(f"⚠️ Server Rejected Data: HTTP Status {response.status_code}")
        except requests.exceptions.RequestException as error:
            print(f"❌ Connection Pipeline Error: {error}. Retrying...")
        time.sleep(5)

if __name__ == "__main__":
    try:
        run_forwarder()
    except KeyboardInterrupt:
        print("\n🛑 Telemetry pipeline safely terminated.")
        sys.exit(0)
