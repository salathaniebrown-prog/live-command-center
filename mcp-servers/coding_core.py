import ast, json, py_compile, subprocess, time
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
CORE_LOG = BASE / "coding_core_audit.json"

def audit_codebase() -> dict:
    files = sorted(BASE.glob("*.py"))
    modules = []
    healthy = 0
    for f in files:
        entry = {"file": f.name, "bytes": f.stat().st_size, "ok": False, "funcs": 0, "classes": 0, "err": ""}
        try:
            py_compile.compile(str(f), doraise=True)
            tree = ast.parse(f.read_text(errors="ignore"))
            entry["funcs"] = sum(isinstance(n, ast.FunctionDef) for n in ast.walk(tree))
            entry["classes"] = sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree))
            entry["ok"] = True
            healthy += 1
        except Exception as exc:
            entry["err"] = str(exc)
        modules.append(entry)

    procs = {}
    for name in ("git_bash_mcp.py", "mesh_3d.py", "mesh_supervisor.sh"):
        res = subprocess.run(["pgrep", "-f", name], capture_output=True, text=True)
        pids = [p for p in res.stdout.strip().splitlines() if p]
        procs[name] = {"running": bool(pids), "pids": pids}

    report = {
        "core": "GIT-BASH-CODING-CORE",
        "epoch": int(time.time()),
        "healthy_modules": f"{healthy}/{len(modules)}",
        "modules": modules,
        "daemons": procs,
    }
    CORE_LOG.write_text(json.dumps(report, indent=2) + "\n")
    return report

if __name__ == "__main__":
    print(json.dumps(audit_codebase(), indent=2))

def repair_code_endings(file_path: str) -> dict:
    p = Path(file_path).expanduser().resolve()
    if not p.exists() or p.suffix not in {".py", ".json", ".sh"}:
        return {"ok": False, "err": "INVALID_TARGET"}
    raw = p.read_text(errors="ignore")
    cleaned = "\n".join(line.rstrip() for line in raw.replace("\r\n", "\n").splitlines()).rstrip()
    if p.suffix == ".py":
        lines = cleaned.splitlines()
        while lines and (lines[-1].strip().endswith((":", "\\", ",")) or lines[-1].strip() in {"try:", "except:", "else:", "finally:"}):
            lines.pop()
        cleaned = "\n".join(lines).rstrip()
        pairs = {"(": ")", "[": "]", "{": "}"}
        stack = []
        for ch in cleaned:
            if ch in pairs:
                stack.append(pairs[ch])
            elif ch in pairs.values() and stack and stack[-1] == ch:
                stack.pop()
        if stack:
            cleaned += "".join(reversed(stack))
        cleaned += "\n"
        p.write_text(cleaned)
        try:
            py_compile.compile(str(p), doraise=True)
            return {"ok": True, "file": p.name, "compiled": True}
        except Exception as exc:
            return {"ok": False, "file": p.name, "err": str(exc)}
    if p.suffix == ".json":
        try:
            obj = json.loads(cleaned)
            p.write_text(json.dumps(obj, indent=2) + "\n")
            return {"ok": True, "file": p.name, "valid_json": True}
        except Exception as exc:
            return {"ok": False, "file": p.name, "err": str(exc)}
    p.write_text(cleaned + "\n")
    return {"ok": True, "file": p.name}
