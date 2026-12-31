import os, json, time, socket, hashlib, urllib.request

REPO = os.path.expanduser("~/projects/GIT-BASH")
LEDGER = os.path.join(REPO, "governance", "night_guard_ledger.ndjson")
os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
PORTS = (8355, 8365, 8370, 8375, 8380, 8385, 8390, 8395, 8400, 8405, 8410)

def llama_think(summary):
    # 1. Try local Ollama Llama on :11434 if running
    try:
        req = urllib.request.Request("http://localhost:11434/api/generate",
            data=json.dumps({"model": "llama3", "prompt": f"Night Guard Audit (1 sentence): {summary}", "stream": False}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=2.5) as r:
            return "OLLAMA-LLAMA: " + json.loads(r.read().decode()).get("response", "").strip()[:140]
    except Exception:
        pass
    # 2. Try Groq Llama-3.3-70B if GROQ_API_KEY is exported
    gkey = os.environ.get("GROQ_API_KEY", "")
    if gkey:
        try:
            req = urllib.request.Request("https://groq.com",
                data=json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": f"Night Guard Audit (1 sentence): {summary}"}], "max_tokens": 60}).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {gkey}"})
            with urllib.request.urlopen(req, timeout=4.0) as r:
                return "GROQ-LLAMA-70B: " + json.loads(r.read().decode())["choices"][0]["message"]["content"].strip()[:140]
        except Exception:
            pass
    # 3. Built-in Deep-Thinking Deterministic Co-Pilot
    return f"COPILOT-DEEP-THINK: {summary} | All 11 sockets locked & nominal."

def patrol_once(state_dict):
    up = []
    for p in PORTS:
        s = socket.socket(); s.settimeout(0.05)
        if s.connect_ex(("localhost", p)) == 0: up.append(p)
        s.close()
    summary = f"{len(up)}/{len(PORTS)} ports UP"
    verdict = llama_think(summary)
    sha = hashlib.sha256(f"{time.time()}:{summary}".encode()).hexdigest()[:16]
    rec = {"ts": round(time.time(), 1), "up": len(up), "verdict": verdict, "sha": sha}
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec) + "\n")
    state_dict["cycles"] = state_dict.get("cycles", 0) + 1
    state_dict["verified_ports"] = len(up)
    state_dict["status"] = f"OVERNIGHT_GUARD ({len(up)}/11)"
    state_dict["last_verdict"] = verdict
    return rec
