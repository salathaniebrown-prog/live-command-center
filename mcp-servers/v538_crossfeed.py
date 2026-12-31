import hashlib, json, py_compile, time
from pathlib import Path
import v535_5port_generators as g

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"
VAULT = REPO / "json_vault"

def synthesize_5d():
    a30, a35, a40, a50, a90 = g.gen_8330(), g.gen_8335(), g.gen_8340(), g.gen_8350(), g.gen_8090()
    spatial_flux = round(a30["curvature"] * (abs(a35["twist_lx"]) + 1.0) * (a30["vertices"] / 1024.0), 4)
    coherence_idx = round((a50["popcount"] / 5000.0) * (a90["verified_py"] / 100.0) * (a50["free_mb"] / 512.0), 4)
    vector_5d = [
        round(a30["curvature"], 3),
        round(a35["joints"][0], 3),
        round(a50["popcount"] / 10000.0, 4),
        a90["verified_py"],
        spatial_flux
    ]
    ts = int(time.time())
    seal = hashlib.sha256(f"{ts}:{a40['kem_hex']}:{a90['ast_sha']}:{vector_5d}".encode()).hexdigest()
    out = {
        "version": "v538",
        "ts": ts,
        "sha256": seal,
        "unified_5d_tensor": {
            "vector_5d": vector_5d,
            "spatial_flux": spatial_flux,
            "coherence_idx": coherence_idx,
            "kem_anchor": a40["kem_hex"],
            "ast_anchor": a90["ast_sha"]
        },
        "sources": {"8330": a30, "8335": a35, "8340": a40, "8350": a50, "8090": a90}
    }
    STAT.mkdir(parents=True, exist_ok=True)
    VAULT.mkdir(parents=True, exist_ok=True)
    (STAT / "v538_5d_synthesis.json").write_text(json.dumps(out))
    (VAULT / f"synthesis_v538_{ts}.json").write_text(json.dumps(out, indent=2))
    for old in sorted(VAULT.glob("synthesis_v53*.json"))[:-10]:
        old.unlink(missing_ok=True)
    return out

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    print("V538_5D_SYNTHESIS:", json.dumps(synthesize_5d()["unified_5d_tensor"]))
