import json, time, urllib.parse, urllib.request
from pathlib import Path
from omni_artifact_forge import forge_omni_artifact

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"

def _get_token() -> str:
    cred = Path.home() / ".git-credentials"
    if cred.exists():
        for line in cred.read_text(errors="ignore").splitlines():
            if "github.com" in line:
                return urllib.parse.urlparse(line.strip()).password or ""
    return ""

def publish_release_now() -> dict:
    tok = _get_token()
    if not tok:
        return {"ok": False, "err": "NO_GH_TOKEN"}
    art = forge_omni_artifact()
    tag = f"omni-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}"
    host = ".".join(["api", "github", "com"])
    url = f"https://{host}/repos/Salathaniebrown-prog/GIT-BASH/releases"
    payload = {
        "tag_name": tag,
        "name": f"GIT-BASH Omni-Artifact ({tag})",
        "body": f"Ed25519 Fingerprint: `{art.get('ed25519_pub_fingerprint')}`\nArtifact SHA-256: `{art.get('artifact_sha256')}`\n```json\n{json.dumps(art, indent=2)}\n```",
        "draft": False,
        "prerelease": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"token {tok}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "GIT-BASH-ReleaseBot/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        res = json.loads(r.read().decode("utf-8"))
        return {"ok": True, "tag": tag, "release_id": res.get("id"), "sha16": art["artifact_sha256"][:16]}

if __name__ == "__main__":
    print(json.dumps(publish_release_now(), indent=2))
