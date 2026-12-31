import os, gc, time, ctypes, sqlite3, v454_causal_prefetch_engine

DB_PATH = os.path.expanduser("~/projects/GIT-BASH/astra_v343_worlds.db")
AUTO_STATE = {"enabled": True, "executions": 0, "last_fix": "STANDBY", "last_ts": "--"}

def step_autopilot(toggle=""):
    if toggle == "on":
        AUTO_STATE["enabled"] = True
    elif toggle == "off":
        AUTO_STATE["enabled"] = False

    causal = v454_causal_prefetch_engine.evaluate_causal_and_merkle("DC_MATRIX")
    top = causal["top_root_cause"]
    prob = float(top["posterior"])

    if AUTO_STATE["enabled"] and prob >= 0.65:
        gc.collect()
        try:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception:
            pass
        try:
            con = sqlite3.connect(DB_PATH, timeout=5)
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            con.commit()
            con.close()
        except Exception:
            pass
        AUTO_STATE["executions"] += 1
        AUTO_STATE["last_fix"] = f"{top['cause']} (P={int(prob*100)}%) -> {top['fix']}"
        AUTO_STATE["last_ts"] = time.strftime("%H:%M:%S")

    return {"version": "v455", "autopilot": AUTO_STATE, "top_cause": top, "merkle": causal["merkle_ledger"]}
