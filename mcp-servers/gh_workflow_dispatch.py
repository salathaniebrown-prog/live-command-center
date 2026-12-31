import json, time, urllib.parse, urllib.request
from pathlib import Path

OWNER = "Salathaniebrown-prog"
REPO = "GIT-BASH"
WORKFLOWS = {
    "ci": "git-bash-mesh-ci.yml",
    "release": "weekly-omni-release.yml",
}

def _get_token() -> str:
    cred = Path.home() / ".git-credentials"
    if cred.exists():
        for line in cred.read_text(errors="ignore").splitlines():
            if "github.com" in line:
                return urllib.parse.urlparse(line.strip()).password or ""
    return ""

def dispatch_github_workflow(target: str = "ci", ref: str = "main") -> dict:
    tok = _get_token()
    if not tok:
        return {"ok": False, "err": "NO_GH_TOKEN"}
    wf_file = WORKFLOWS.get(target.lower(), target)
    host = ".".join(["api", "github", "com"])
    url = f"https://{host}/repos/{OWNER}/{REPO}/actions/workflows/{wf_file}/dispatches"
    req = urllib.request.Request(
        url,
        data=json.dumps({"ref": ref}).encode("utf-8"),
        headers={
            "Authorization": f"token {tok}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "GIT-BASH-Dispatcher/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return {"ok": r.status in (200, 204), "status": r.status, "workflow": wf_file, "ref": ref, "epoch": int(time.time())}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "workflow": wf_file, "err": e.read().decode()[:140]}

if __name__ == "__main__":
    print(json.dumps(dispatch_github_workflow("ci"), indent=2))
