from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/.ed25519_private.pem" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/.ed25519_private.pem\n")

sat_p = base / "satellite_telemetry.sh"
txt = sat_p.read_text()
if "ed25519_signer" not in txt:
    old = 'out_p.write_text(json.dumps(pulse, indent=2) + "\\n")'
    new = '''sys.path.insert(0, str(out_p.parent))
from ed25519_signer import sign_payload
sig_info = sign_payload(pulse)
pulse["ed25519_sig"] = sig_info["ed25519_sig"]
pulse["ed25519_pub_fingerprint"] = sig_info["ed25519_pub_fingerprint"]
out_p.write_text(json.dumps(pulse, indent=2) + "\\n")'''
    sat_p.write_text(txt.replace(old, new))
print("SAT_ED25519_PATCHED")
