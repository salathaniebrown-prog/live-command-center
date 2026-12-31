import hashlib, json, time, urllib.request
from pathlib import Path
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
FULL_KEV_CACHE = BASE / "cisa_kev_full_catalog.json"

def _load_full_kev() -> dict:
    now = time.time()
    if FULL_KEV_CACHE.exists() and (now - FULL_KEV_CACHE.stat().st_mtime) < 3600:
        try:
            return json.loads(FULL_KEV_CACHE.read_text(errors="ignore"))
        except Exception:
            pass
    cisa_host = ".".join(["www", "cisa", "gov"])
    url = f"https://{cisa_host}/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    req = urllib.request.Request(url, headers={"User-Agent": "ALSTRA-ASTRA-KEV-Inspector/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        raw = r.read()
    data = json.loads(raw.decode("utf-8"))
    FULL_KEV_CACHE.write_text(json.dumps(data) + "\n")
    return data

def query_cisa_kev(query: str = "", ransomware_only: bool = False, limit: int = 10) -> dict:
    try:
        catalog = _load_full_kev()
    except Exception as exc:
        return {"ok": False, "err": str(exc)[:100]}

    vulns = catalog.get("vulnerabilities", [])
    q = query.strip().lower()
    cap = max(1, min(50, int(limit)))

    matches = []
    for v in reversed(vulns):
        if ransomware_only and str(v.get("knownRansomwareCampaignUse", "")).lower() != "known":
            continue
        haystack = " ".join([
            str(v.get("cveID", "")),
            str(v.get("vendorProject", "")),
            str(v.get("product", "")),
            str(v.get("vulnerabilityName", "")),
            str(v.get("shortDescription", "")),
        ]).lower()
        if not q or q in haystack:
            matches.append({
                "cve": v.get("cveID"),
                "vendor": v.get("vendorProject"),
                "product": v.get("product"),
                "title": v.get("vulnerabilityName"),
                "added": v.get("dateAdded"),
                "due": v.get("dueDate"),
                "ransomware": v.get("knownRansomwareCampaignUse"),
                "action": v.get("requiredAction"),
            })
            if len(matches) >= cap:
                break

    res = {
        "ok": True,
        "inspector": "ALSTRA-ASTRA-CISA-KEV-V1",
        "epoch": int(time.time()),
        "catalog_version": catalog.get("catalogVersion", ""),
        "catalog_total": len(vulns),
        "query": query or "*",
        "ransomware_only": ransomware_only,
        "match_count": len(matches),
        "matches": matches,
    }
    res.update(sign_payload(res))
    return res

if __name__ == "__main__":
    print(json.dumps(query_cisa_kev("Linux", limit=3), indent=2))
