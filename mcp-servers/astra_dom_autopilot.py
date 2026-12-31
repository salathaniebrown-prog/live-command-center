import json, time, sqlite3, urllib.request
from astra_shm_bus import read_shm_pose

DB_PATH = "astra_v343_worlds.db"

def compile_model_dom(prompt_text=""):
    t = time.time()
    raw = (prompt_text or "").strip()
    shm = read_shm_pose()
    source = "MODEL_DIRECTIVE"

    # If no manual prompt passed, query local Ollama (:11434) or derive from live SHM kinematics
    if not raw:
        try:
            body = json.dumps({"model": "qwen2.5-coder:3b", "prompt": "Pick one keyword: HEAL, GD01, QUEST3, GALLERY, SQL", "stream": False}).encode("utf-8")
            req = urllib.request.Request("http://localhost:11434/api/generate", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=0.45) as r:
                raw = json.loads(r.read().decode("utf-8")).get("response", "").strip()
                if raw:
                    source = "OLLAMA:11434"
        except Exception:
            pass

    if not raw:
        gm = shm.get("gd01_mode", 0)
        raw = ["GD01_BIPED", "GD01_HYBRID", "GD01_AERO"][gm]
        source = f"SHM_SEQ#{shm.get('seq', 0)}"

    up = raw.upper()
    actions = []
    if up.startswith("CARD:") or "CREATE_CARD" in up or "INJECT" in up:
        payload = raw.split(":", 1)[1].strip() if ":" in raw else raw
        parts = [x.strip() for x in payload.split("|", 1)]
        c_title = (parts[0] or "MODEL TELEMETRY NODE")[:36].upper()
        c_body = (parts[1] if len(parts) > 1 else f"Live model synthesis @ {time.strftime('%H:%M:%S')} | SHM#{shm.get('seq', 0)}")[:140]
        actions.append({"op": "CREATE_CARD", "title": c_title, "body": c_body})
    elif up.startswith("THEME:") or "SET_CSS" in up or "GOLD" in up or "EMERALD" in up or "CRIMSON" in up:
        palette = {
            "GOLD": ("#ffd86b", "rgba(255,216,107,0.48)"),
            "EMERALD": ("#4dffb8", "rgba(77,255,184,0.48)"),
            "CRIMSON": ("#ff6b81", "rgba(255,107,129,0.48)"),
            "CYAN": ("#00f0ff", "rgba(0,229,255,0.45)"),
        }
        chosen = next((k for k in palette if k in up), "GOLD")
        fg, bd = palette[chosen]
        actions.append({"op": "SET_CSS", "theme": chosen, "fg": fg, "border": bd})
    elif "HEAL" in up or "PORT" in up:
        actions.append({"op": "CLICK_TEXT", "match": "HEAL & LAUNCH", "badge": "MODEL->HEAL_13"})
    elif "GD01" in up or "MECHA" in up or "AERO" in up:
        actions.append({"op": "CLICK_TEXT", "match": "GD01 MANNED", "badge": "MODEL->GD01_MORPH"})
    elif "QUEST" in up or "UNITREE" in up or "IK" in up:
        actions.append({"op": "CLICK_TEXT", "match": "META QUEST 3", "badge": "MODEL->QUEST3_IK"})
    elif "GALLERY" in up or "LIGHTBOX" in up or "BLUEPRINT" in up:
        actions.append({"op": "OPEN_LB", "index": 0, "badge": "MODEL->LIGHTBOX"})
    elif "SQL" in up or "DB" in up:
        actions.append({"op": "OPEN_SQL", "badge": "MODEL->SQLITE_WAL"})
    else:
        actions.append({"op": "PULSE_HEADER", "text": raw[:48], "badge": "MODEL->HUD_SYNC"})

    con = sqlite3.connect(DB_PATH, timeout=5)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("CREATE TABLE IF NOT EXISTS astra_dom_autopilot (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, source TEXT, prompt TEXT, actions_json TEXT);")
    cur = con.execute("INSERT INTO astra_dom_autopilot (ts, source, prompt, actions_json) VALUES (?, ?, ?, ?);", (t, source, raw[:120], json.dumps(actions)))
    wal_id = cur.lastrowid
    con.commit()
    con.close()

    return {"ok": True, "wal_id": wal_id, "source": source, "input": raw[:80], "actions": actions}
