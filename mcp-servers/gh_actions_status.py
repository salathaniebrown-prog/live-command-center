import json, time, urllib.parse, urllib.request
from pathlib import Path

OWNER = "Salathaniebrown-prog"
REPO = "GIT-BASH"

def _get_token() -> str:
    cred = Path.home() / ".git-credentials"
    if cred.exists():
        for line in cred.read_text(errors="ignore").splitlines():
            if "github.com" in line:
                return urllib.parse.urlparse(line.strip()).password or ""
    return ""

def fetch_gh_actions_runs() -> dict:
    tok = _get_token()
    host = ".".join(["api", "github", "com"])
    url = f"https://{host}/repos/{OWNER}/{REPO}/actions/runs?per_page=4"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "GIT-BASH-CI-Poller/1.0"}
    if tok:
        headers["Authorization"] = f"token {tok}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        runs = [
            {
                "id": x.get("id"),
                "name": x.get("name"),
                "status": x.get("status"),
                "conclusion": x.get("conclusion") or "running",
                "sha": str(x.get("head_sha", ""))[:7],
            }
            for x in data.get("workflow_runs", [])
        ]
        return {"ok": True, "epoch": int(time.time()), "runs": runs}
    except Exception as exc:
        return {"ok": False, "err": str(exc)[:90], "runs": []}

if __name__ == "__main__":
    print(json.dumps(fetch_gh_actions_runs(), indent=2))
