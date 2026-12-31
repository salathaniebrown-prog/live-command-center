import os, json, urllib.request

raw = urllib.request.urlopen("http://localhost:8355/api/v13/mission_bus", timeout=2).read().decode()
data = json.loads(raw)
print("LIVE KEYS:", list(data.keys()))
