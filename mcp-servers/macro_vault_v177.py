import json, os, time

BASE = os.path.expanduser("~/projects/GIT-BASH")
MACRO_FILE = os.path.join(BASE, ".json_vault", "mission_macro.json")
os.makedirs(os.path.dirname(MACRO_FILE), exist_ok=True)

DEFAULT_MACRO = ["G1", "TWIST", "USD", "SEAL"]

def load_macro():
    if not os.path.isfile(MACRO_FILE):
        return dict(version="v177", steps=list(DEFAULT_MACRO), saved_ts=0)
    try:
        return json.load(open(MACRO_FILE))
    except Exception:
        return dict(version="v177", steps=list(DEFAULT_MACRO), saved_ts=0)

def save_macro(steps_csv):
    raw = [s.strip().upper() for s in str(steps_csv or "").split(",") if s.strip()]
    steps = raw if raw else list(DEFAULT_MACRO)
    data = dict(version="v177", steps=steps, saved_ts=int(time.time()))
    with open(MACRO_FILE, "w") as f:
        json.dump(data, f, indent=2)
    return data
