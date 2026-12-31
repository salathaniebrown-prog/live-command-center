import hashlib, json, math, os, smtplib, ssl, time, urllib.request
from email.message import EmailMessage
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
STATE = BASE / "mesh_state.json"
MANIFEST = BASE / "manifest_telemetry.json"
ENV_FILE = BASE / ".env.smtp"
ROOTS = [
    (Path.home() / "projects").resolve(),
    (Path.home() / "alstra-workspace").resolve(),
    (Path.home() / "astra-enterprise-core").resolve(),
]
_CACHE = {"ts": 0.0, "data": None}

def load_env():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    try:
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return "0" * 64

def fetch_live_solar() -> dict:
    now = time.time()
    if _CACHE["data"] and (now - _CACHE["ts"]) < 300:
        return _CACHE["data"]
    url = (
        "https://open-meteo.com"
        "?latitude=36.0726&longitude=-79.7920"
        "&current=shortwave_radiation,direct_radiation,diffuse_radiation,cloud_cover,temperature_2m"
        "&hourly=shortwave_radiation&past_hours=24&forecast_hours=1&timezone=America%2FNew_York"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GIT-BASH-TelemetrySpine/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            raw_bytes = r.read()
            payload = json.loads(raw_bytes.decode("utf-8"))
        cur = payload.get("current", {})
        hr = payload.get("hourly", {})
        series = [round(float(x or 0.0), 1) for x in hr.get("shortwave_radiation", [])[-24:]]
        times = hr.get("time", [])[-24:]
        res = {
            "verified_live": True,
            "source": "https://open-meteo.com (Greensboro 36.0726N,-79.7920W)",
            "observation_time": cur.get("time", ""),
            "irradiance_wm2": round(float(cur.get("shortwave_radiation", 0.0)), 1),
            "direct_wm2": round(float(cur.get("direct_radiation", 0.0)), 1),
            "diffuse_wm2": round(float(cur.get("diffuse_radiation", 0.0)), 1),
            "cloud_cover_pct": cur.get("cloud_cover", 0),
            "temp_c": cur.get("temperature_2m", 0.0),
            "sparkline_24h_wm2": series,
            "sparkline_times": times,
            "payload_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        }
        _CACHE["ts"] = now
        _CACHE["data"] = res
        return res
    except Exception as exc:
        return {
            "verified_live": False,
            "error": str(exc),
            "irradiance_wm2": 0.0,
            "sparkline_24h_wm2": [],
        }

def build_manifest(nodes: list, jsons: dict) -> dict:
    ts = int(time.time())
    entries = []
    for name, info in sorted(jsons.items()):
        p = Path(info["path"])
        entries.append({
            "name": name,
            "path": str(p),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size if p.exists() else 0,
        })
    solar = fetch_live_solar()
    manifest = {
        "schema": "GIT-BASH-VERIFIED-MANIFEST-V2",
        "epoch": ts,
        "online": sum(1 for n in nodes if n["online"]),
        "total": len(nodes),
        "solar_spine": solar,
        "artifacts": entries,
    }
    raw_manifest = json.dumps(manifest, sort_keys=True).encode("utf-8")
    manifest["manifest_sha256"] = hashlib.sha256(raw_manifest).hexdigest()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest

def sync_email(manifest: dict, to_addr: str = "") -> dict:
    load_env()
    user = os.getenv("SMTP_USER", "")
    pw = os.getenv("SMTP_PASS", "")
    dest = to_addr or os.getenv("SMTP_TO", user)
    host = os.getenv("SMTP_HOST", "https://gmail.com")
    port = int(os.getenv("SMTP_PORT", "465"))
    if not (user and pw and dest):
        return {"ok": False, "err": "MISSING_ENV_SMTP"}
    sol = manifest.get("solar_spine", {})
    msg = EmailMessage()
    msg["Subject"] = (
        f"[VERIFIED MANIFEST] {manifest['online']}/{manifest['total']} NODES | "
        f"{sol.get('irradiance_wm2', 0)} W/m2 | SHA:{manifest['manifest_sha256'][:12]}"
    )
    msg["From"] = user
    msg["To"] = dest
    msg.set_content(json.dumps(manifest, indent=2))
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=12) as s:
        s.login(user, pw)
        resp = s.send_message(msg)
    return {
        "ok": True,
        "to": dest,
        "manifest_sha256": manifest["manifest_sha256"],
        "solar_verified": sol.get("verified_live", False),
        "smtp_refused": resp,
    }
