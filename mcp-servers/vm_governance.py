import json, random, time
from vm_index import WRITE_Q

GOV_STATE = {
    "framework": "NIST-AI-RMF + ISO-42001 // 4K GOVERNANCE",
    "data_quality_pct": 99.96,
    "hallucination_rate_pct": 0.02,
    "grounding_policy": "STRICT_SHA256_CITATION_LOCK",
    "rbac_mode": "ZERO_TRUST_ABAC_ENFORCED",
    "pii_redaction": "ACTIVE_INLINE_DLP",
    "threats_mitigated": 29,
    "threats": [
        {"ts": "15:31:12", "type": "PROMPT_INJECTION_OVERRIDE", "source": "API-GW-EXT-04", "severity": "HIGH", "mitigation": "SANDBOX_STRIPPED_0MS"},
        {"ts": "15:27:45", "type": "DATA_POISONING_DRIFT", "source": "INGEST-PIPE-B2", "severity": "CRITICAL", "mitigation": "QUARANTINED_SCHEMA_FAIL"},
        {"ts": "15:19:08", "type": "MODEL_WEIGHT_EXFIL_PROBE", "source": "10.244.8.19 (UNAUTH)", "severity": "HIGH", "mitigation": "RBAC_DENIED_TOKEN_REVOKED"}
    ],
    "generated_widgets": []
}

def get_governance_status():
    return {"ok": True, "gov": GOV_STATE}

def simulate_ai_threat_mitigation():
    vectors = [
        ("INDIRECT_PROMPT_INJECTION", "RAG-DOC-UPLOAD", "HIGH", "SANDBOX_ISOLATED"),
        ("PII_LEAKAGE_EGRESS_ATTEMPT", "INFERENCE-NODE-07", "CRITICAL", "DLP_MASKED_BLOCKED"),
        ("RBAC_PRIVILEGE_ESCALATION", "SVC-ACCOUNT-ANON", "HIGH", "ABAC_POLICY_REJECTED"),
        ("EMBEDDING_POISONING_VECTOR", "VECTOR-DB-SYNC", "MEDIUM", "CHECKSUM_REJECTED")
    ]
    vec, src, sev, act = random.choice(vectors)
    GOV_STATE["threats_mitigated"] += 1
    GOV_STATE["data_quality_pct"] = round(random.uniform(99.94, 99.99), 2)
    entry = {"ts": time.strftime("%H:%M:%S"), "type": vec, "source": src, "severity": sev, "mitigation": act}
    GOV_STATE["threats"].insert(0, entry)
    GOV_STATE["threats"] = GOV_STATE["threats"][:8]
    WRITE_Q.put((time.time(), 8355, "gov.threat_block", json.dumps(entry)[:256]))
    return {"ok": True, "mitigated": entry, "total_mitigated": GOV_STATE["threats_mitigated"]}

def generate_nocode_widget(preset="HALLUCINATION_SHIELD"):
    presets = {
        "HALLUCINATION_SHIELD": {"title": "AI GROUNDING & HALLUCINATION GUARD", "val": "0.02% DRIFT", "sub": "NIST-AI-RMF // 99.96% Data Quality"},
        "RBAC_ZERO_TRUST": {"title": "ZERO-TRUST ABAC & DLP GATE", "val": "100% ENFORCED", "sub": "Inline PII Redaction + Token Lock"},
        "NC68_COMPUTE_SLA": {"title": "NC-68 / PTI-GSO AI CLUSTER SLA", "val": "99.999% UPTIME", "sub": "2,590 MW Global Mesh Verified"}
    }
    w = presets.get(preset, presets["HALLUCINATION_SHIELD"]).copy()
    w["id"] = f"W-{int(time.time()) % 10000}"
    if not any(x["title"] == w["title"] for x in GOV_STATE["generated_widgets"]):
        GOV_STATE["generated_widgets"].append(w)
    WRITE_Q.put((time.time(), 8355, "gov.gen_widget", json.dumps(w)[:256]))
    return {"ok": True, "widget": w, "widgets": GOV_STATE["generated_widgets"]}
