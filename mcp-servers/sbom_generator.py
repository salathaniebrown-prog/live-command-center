import hashlib, json, subprocess, time, uuid
from pathlib import Path
from kev_inspector import _load_full_kev
from ed25519_signer import sign_payload

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
SBOM_OUT = BASE / "alstra_astra_sbom.json"

def _collect_components() -> list:
    components = []

    # 1. Python packages
    pip_res = subprocess.run(["pip", "list", "--format=json"], capture_output=True, text=True)
    if pip_res.returncode == 0:
        for p in json.loads(pip_res.stdout):
            name, ver = p.get("name", ""), p.get("version", "")
            components.append({
                "type": "library",
                "name": name,
                "version": ver,
                "purl": f"pkg:pypi/{name.lower()}@{ver}",
                "ecosystem": "pypi",
            })

    # 2. Termux system packages
    dpkg_res = subprocess.run(["dpkg-query", "-W", "-f=${Package}\t${Version}\n"], capture_output=True, text=True)
    if dpkg_res.returncode == 0:
        for line in dpkg_res.stdout.splitlines():
            if "\t" in line:
                name, ver = line.split("\t", 1)
                components.append({
                    "type": "operating-system",
                    "name": name,
                    "version": ver,
                    "purl": f"pkg:deb/termux/{name}@{ver}",
                    "ecosystem": "termux-dpkg",
                })

    return components

def generate_cyclonedx_sbom() -> dict:
    components = _collect_components()
    kev_vulns = []
    try:
        kev_vulns = _load_full_kev().get("vulnerabilities", [])
    except Exception:
        pass

    comp_names = {c["name"].lower() for c in components if len(c["name"]) >= 4}
    kev_exposures = []
    for v in kev_vulns[-100:]:
        prod = str(v.get("product", "")).lower()
        if any(cn == prod or (len(prod) >= 5 and prod in cn) for cn in comp_names):
            kev_exposures.append({
                "cve": v.get("cveID"),
                "vendor": v.get("vendorProject"),
                "product": v.get("product"),
                "due": v.get("dueDate"),
            })

    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "component": {
                "type": "application",
                "name": "ALSTRA-ASTRA-ROC-MESH",
                "version": "2.0.0",
            },
        },
        "components": components,
        "summary": {
            "total_components": len(components),
            "pypi_count": sum(1 for c in components if c["ecosystem"] == "pypi"),
            "termux_pkg_count": sum(1 for c in components if c["ecosystem"] == "termux-dpkg"),
            "kev_exposure_count": len(kev_exposures),
            "kev_exposures": kev_exposures,
        },
    }
    raw = json.dumps(sbom, sort_keys=True).encode("utf-8")
    sbom["sbom_sha256"] = hashlib.sha256(raw).hexdigest()
    sbom.update(sign_payload(sbom))
    SBOM_OUT.write_text(json.dumps(sbom, indent=2) + "\n")
    return sbom

if __name__ == "__main__":
    s = generate_cyclonedx_sbom()
    print(json.dumps(s["summary"], indent=2))
