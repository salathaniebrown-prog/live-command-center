import ast, json, py_compile, socket, subprocess, time
from pathlib import Path
from crypto_compat import HAS_RUST_CRYPTO
from ed25519_signer import sign_payload, verify_payload
from nasa_gibs_earth import TEX_PATH as EARTH_TEX

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"

def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except Exception:
        return False

def run_full_doctor() -> dict:
    py_files = sorted(BASE.glob("*.py"))
    mod_ok, mod_err = 0, []
    for f in py_files:
        try:
            py_compile.compile(str(f), doraise=True)
            ast.parse(f.read_text(errors="ignore"))
            mod_ok += 1
        except Exception as exc:
            mod_err.append({"file": f.name, "err": str(exc)})

    probe = {"doctor": "GIT-BASH", "ts": int(time.time())}
    signed = sign_payload(probe)
    sig_check = verify_payload({**probe, **signed})

    ports = {
        "mcp_sse_8310": _port_open(8310),
        "webgl_hud_8320": _port_open(8320),
        "lan_mirror_8321": _port_open(8321),
    }
    report = {
        "status": "HEALTHY" if (mod_ok == len(py_files) and sig_check.get("verified")) else "DEGRADED",
        "epoch": int(time.time()),
        "python_modules": {"compiled": f"{mod_ok}/{len(py_files)}", "errors": mod_err},
        "crypto_abi": {
            "rust_extension_loaded": HAS_RUST_CRYPTO,
            "active_backend": sig_check.get("backend", "openssl-cli"),
            "ed25519_self_test": sig_check.get("verified", False),
            "fingerprint": sig_check.get("fingerprint", ""),
        },
        "nasa_gibs_texture": {
            "cached": EARTH_TEX.exists(),
            "bytes": EARTH_TEX.stat().st_size if EARTH_TEX.exists() else 0,
        },
        "services": ports,
        "json_artifacts": len(list(BASE.glob("*.json"))),
    }
    return report

if __name__ == "__main__":
    print(json.dumps(run_full_doctor(), indent=2))
