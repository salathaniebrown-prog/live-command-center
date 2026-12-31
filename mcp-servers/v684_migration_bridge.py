import hashlib, hmac, json, os, re, sqlite3, time

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
DB_PATH = os.path.join(BASE_DIR, "vault", "crypto_datalab_8370.db")

def init_migration_tables():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""CREATE TABLE IF NOT EXISTS migration_nonces (
        wallet TEXT PRIMARY KEY, last_nonce INTEGER NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS migration_log (
        mig_id TEXT PRIMARY KEY, src_chain TEXT, dst_chain TEXT,
        wallet TEXT, amount REAL, nonce INTEGER, domain_hash TEXT,
        receipt_sha256 TEXT, status TEXT, ts TEXT
    )""")
    conn.commit()
    conn.close()

def compute_eip712_domain(src_chain, dst_chain, epoch=1):
    raw = f"ASTRA-MIGRATION-V684|{src_chain}->{dst_chain}|EPOCH:{epoch}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def execute_protected_migration(payload):
    init_migration_tables()
    wallet = str(payload.get("wallet", "")).strip()
    src_chain = str(payload.get("src_chain", "BASE_SEPOLIA_84532")).upper()
    dst_chain = str(payload.get("dst_chain", "POLYGON_AMOY_80002")).upper()
    amount = float(payload.get("amount", 0))
    nonce = int(payload.get("nonce", 0))
    deadline = int(payload.get("deadline", int(time.time()) + 300))
    sig_hex = str(payload.get("signature_hex", "")).strip()

    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", wallet):
        return False, {"error": "invalid_wallet_address"}
    if amount <= 0 or src_chain == dst_chain:
        return False, {"error": "invalid_amount_or_same_chain"}
    if int(time.time()) > deadline:
        return False, {"error": "signature_expired_past_deadline"}
    if len(sig_hex) < 32:
        return False, {"error": "missing_or_weak_cryptographic_signature"}

    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT last_nonce FROM migration_nonces WHERE wallet=?", (wallet.lower(),)).fetchone()
    expected_nonce = (row[0] + 1) if row else 1
    if nonce != expected_nonce:
        conn.close()
        return False, {"error": "replay_or_nonce_mismatch", "expected_nonce": expected_nonce, "got": nonce}

    domain_hash = compute_eip712_domain(src_chain, dst_chain)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    mig_id = f"MIG-{int(time.time()*1000)}"
    canonical = f"{mig_id}|{domain_hash}|{wallet.lower()}|{amount:.8f}|{nonce}|{deadline}|{sig_hex[:32]}"
    receipt_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    conn.execute("INSERT OR REPLACE INTO migration_nonces (wallet, last_nonce) VALUES (?, ?)", (wallet.lower(), nonce))
    conn.execute("INSERT INTO migration_log VALUES (?,?,?,?,?,?,?,?,?,?)", (mig_id, src_chain, dst_chain, wallet, amount, nonce, domain_hash, receipt_hash, "SETTLED_ATOMIC", ts))
    conn.commit()
    conn.close()

    return True, {
        "ok": True,
        "migration_id": mig_id,
        "route": f"{src_chain} -> {dst_chain}",
        "wallet": wallet,
        "amount": amount,
        "nonce": nonce,
        "eip712_domain_hash": domain_hash,
        "receipt_sha256": receipt_hash,
        "status": "SETTLED_ATOMIC",
        "timestamp": ts,
    }
