import hashlib, json, os, re, sqlite3, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
KNOWLEDGE_DB = os.path.join(BASE_DIR, "vault", "local_knowledge", "sovereign_training_vault.db")

BLOCKED_EGRESS_PATTERNS = [
    r"BEGIN (?:EC |RSA |OPENSSH )?PRIVATE KEY",
    r"0x[0-9a-fA-F]{64}",
    r"vault/.*\.pem",
    r"sovereign_training_vault",
    r"training_weights|raw_dataset|seed_phrase|mnemonic",
]

def init_knowledge_vault():
    os.makedirs(os.path.dirname(KNOWLEDGE_DB), exist_ok=True)
    conn = sqlite3.connect(KNOWLEDGE_DB)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""CREATE TABLE IF NOT EXISTS local_knowledge (
        entry_id TEXT PRIMARY KEY, domain TEXT, topic TEXT,
        payload_json TEXT, sha256 TEXT, residency TEXT, ts TEXT
    )""")
    conn.commit()
    conn.close()

def seal_local_knowledge(domain, topic, data_obj):
    init_knowledge_vault()
    raw = json.dumps(data_obj, sort_keys=True)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    eid = f"KNOW-{int(time.time()*1000)}"
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    conn = sqlite3.connect(KNOWLEDGE_DB)
    conn.execute("INSERT INTO local_knowledge VALUES (?,?,?,?,?,?,?)", (eid, domain, topic, raw, digest, "DEVICE_LOCAL_ONLY_NO_EGRESS", ts))
    conn.commit()
    conn.close()
    return {"ok": True, "entry_id": eid, "domain": domain, "residency": "DEVICE_LOCAL_ONLY_NO_EGRESS", "sha256": digest, "ts": ts}

def inspect_outbound_payload(text):
    s = str(text or "")
    for pat in BLOCKED_EGRESS_PATTERNS:
        if re.search(pat, s, re.IGNORECASE):
            return False, f"DLP_BLOCKED_SENSITIVE_PATTERN:{pat}"
    return True, "SAFE_TELEMETRY_ONLY"

def get_vault_summary():
    init_knowledge_vault()
    conn = sqlite3.connect(KNOWLEDGE_DB)
    cnt = conn.execute("SELECT COUNT(*) FROM local_knowledge").fetchone()[0]
    recent = conn.execute("SELECT entry_id, domain, topic, sha256, ts FROM local_knowledge ORDER BY rowid DESC LIMIT 5").fetchall()
    conn.close()
    return {"ok": True, "version": "v691", "egress_policy": "STRICT_LOCAL_TRAINING_AND_KEYS", "sealed_entries": cnt, "recent": recent}
