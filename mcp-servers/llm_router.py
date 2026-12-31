import hashlib, json, os, time, urllib.request
from pathlib import Path
from telemetry_spine import BASE, load_env, sync_email
from ed25519_signer import sign_payload

ENV_LLM = BASE / ".env.llm"
MODELS = {
    "qwen": "Qwen/Qwen2.5-7B-Instruct",
    "llama": "meta-llama/Llama-3.1-8B-Instruct",
    "deepseek": "deepseek-ai/DeepSeek-R1-Distill-Llama-8B",
    "gemini": "gemini-2.5-flash",
}

def _load_llm_env():
    if ENV_LLM.exists():
        for line in ENV_LLM.read_text(errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def _alstra_context() -> str:
    snap_f = BASE / "mesh_snapshot.json"
    if not snap_f.exists():
        return "ALSTRA_MESH:PENDING"
    d = json.loads(snap_f.read_text(errors="ignore"))
    alstra_nodes = [n for n in d.get("nodes", []) if "alstra" in n["id"] or "astra" in n["id"]]
    return json.dumps({
        "alstra_nodes": alstra_nodes,
        "online": f"{d.get('online', 0)}/{d.get('total', 0)}",
        "solar_wm2": d.get("manifest", {}).get("solar_spine", {}).get("irradiance_wm2", 0),
        "sats": d.get("sat", {}).get("total_tracked_satellites", 0),
    })

def _call_gemini(prompt: str, sys_msg: str) -> str:
    g_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY", "")
    if not g_key:
        raise RuntimeError("MISSING_GEMINI_KEY")
    g_host = ".".join(["generativelanguage", "googleapis", "com"])
    url = f"https://{g_host}/v1beta/models/gemini-2.5-flash:generateContent?key={g_key}"
    body = {"contents": [{"parts": [{"text": f"{sys_msg}\n\n{prompt}"}]}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=25) as r:
        resp = json.loads(r.read().decode("utf-8"))
    return resp["candidates"][0]["content"]["parts"][0]["text"]

def query_model(role: str, prompt: str, send_email_receipt: bool = False) -> dict:
    _load_llm_env()
    load_env()
    role_k = role.lower()
    model_id = MODELS.get(role_k, MODELS["qwen"])
    sys_msg = f"You are Alstra-Council ({model_id}) inside GIT-BASH. Live context: {_alstra_context()}"

    if role_k == "gemini":
        reply = _call_gemini(prompt, sys_msg)
    else:
        api_key = os.getenv("LLM_API_KEY", "")
        if not api_key:
            return {"ok": False, "err": "SET_LLM_API_KEY_IN_.env.llm", "model": model_id}
        base_host = os.getenv("LLM_API_HOST", ".".join(["router", "huggingface", "co"]))
        api_path = os.getenv("LLM_API_PATH", "/v1/chat/completions")
        body = {
            "model": model_id,
            "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt}],
            "max_tokens": 512,
            "temperature": 0.2,
        }
        req = urllib.request.Request(
            f"https://{base_host}{api_path}",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "GIT-BASH-Alstra/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            resp = json.loads(r.read().decode("utf-8"))
        reply = resp["choices"][0]["message"]["content"]

    result = {
        "ok": True,
        "role": role_k,
        "model": model_id,
        "epoch": int(time.time()),
        "reply": reply,
        "reply_sha256": hashlib.sha256(reply.encode("utf-8")).hexdigest()[:16],
    }
    result.update(sign_payload(result))
    if send_email_receipt:
        snap_f = BASE / "mesh_snapshot.json"
        manifest = json.loads(snap_f.read_text()).get("manifest", {}) if snap_f.exists() else {}
        manifest["alstra_ai_receipt"] = {k: v for k, v in result.items() if k != "public_key_pem"}
        result["email_sync"] = sync_email(manifest, os.getenv("SMTP_TO", "Salathaniebrown@gmail.com"))
    return result

def run_tri_model_council(prompt: str, email_receipt: bool = False) -> dict:
    council = {}
    for role in ("qwen", "llama", "deepseek", "gemini"):
        try:
            council[role] = query_model(role, prompt, send_email_receipt=False)
        except Exception as exc:
            council[role] = {"ok": False, "err": str(exc)[:100]}
    out = {"ok": True, "bridge": "ALSTRA-QUAD-COUNCIL", "epoch": int(time.time()), "council": council}
    out.update(sign_payload(out))
    (BASE / "alstra_council_last.json").write_text(json.dumps(out, indent=2) + "\n")
    if email_receipt:
        snap_f = BASE / "mesh_snapshot.json"
        manifest = json.loads(snap_f.read_text()).get("manifest", {}) if snap_f.exists() else {}
        manifest["alstra_quad_council"] = {k: v for k, v in out.items() if k != "public_key_pem"}
        out["email_sync"] = sync_email(manifest, "Salathaniebrown@gmail.com")
    return out
