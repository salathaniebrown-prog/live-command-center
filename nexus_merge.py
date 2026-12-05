import ast, glob, hashlib, json, os, re, shutil, subprocess, tempfile
from nexus_core import ROOT_DIR, STATE

def repair_and_check(code, target=""):
    code = code.replace("\r\n", "\n").strip()
    if code.lstrip().startswith(("{", "[")):
        try:
            obj = json.loads(code)
            return True, "JSON->PY AST OK", f"# [NEXUS API SNAPSHOT]\nAPI_PAYLOAD = {repr(obj)}\n"
        except Exception as e:
            return False, f"JSON Error: {e}", code
    lang = "bash" if target.endswith(".sh") or code.lstrip().startswith("#!/") else "python"
    if lang == "python":
        pairs = {"(": ")", "[": "]", "{": "}"}
        st = []
        for c in code:
            if c in pairs: st.append(pairs[c])
            elif c in pairs.values() and st and st[-1] == c: st.pop()
        if st: code += "".join(reversed(st))
        if code.endswith(":"): code += "\n    pass"
        code += "\n# [NEXUS EOF GUARD]\n"
        try:
            ast.parse(code)
            return True, "AST OK", code
        except SyntaxError as e:
            return False, f"SyntaxError line {e.lineno}", code
    code += "\n# [NEXUS BASH GUARD]\n"
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as t:
        t.write(code)
        p = t.name
    res = subprocess.run(["bash", "-n", p], capture_output=True, text=True)
    os.remove(p)
    return (res.returncode == 0), ("BASH OK" if res.returncode == 0 else res.stderr.strip()), code

def merge_snippet(raw_code, mode="merge", manual_target=""):
    if manual_target and manual_target not in ("AUTO", "NEW_FILE"):
        cand = os.path.abspath(os.path.join(ROOT_DIR, manual_target.lstrip("/")))
        target = cand if cand.startswith(os.path.abspath(ROOT_DIR)) else os.path.join(ROOT_DIR, os.path.basename(manual_target))
        os.makedirs(os.path.dirname(target), exist_ok=True)
    else:
        tokens = set(re.findall(r"[a-zA-Z_]{4,}", raw_code.lower()))
        target, best = os.path.join(ROOT_DIR, "nexus_merged_module.py"), 0
        for p in glob.glob(os.path.join(ROOT_DIR, "**/*"), recursive=True):
            if os.path.isfile(p) and p.endswith((".py", ".sh", ".js")):
                with open(p, "r", errors="ignore") as f: txt = f.read(8000).lower()
                sc = sum(1 for t in tokens if t in txt)
                if sc > best: best, target = sc, p
    ok, msg, fixed = repair_and_check(raw_code, target)
    if not ok:
        STATE["cyber"]["sandbox_blocks"] += 1
        return False, {"ok": False, "error": msg, "repaired_code": fixed}
    STATE["cyber"]["sandbox_passes"] += 1
    if os.path.exists(target): shutil.copy2(target, target + ".nexus.bak")
    with open(target, "w" if mode == "overwrite" else "a", encoding="utf-8") as f:
        f.write(("\n# === NEXUS MERGE ===\n" if mode != "overwrite" else "") + fixed)
    h = hashlib.sha256(fixed.encode()).hexdigest()[:10]
    STATE["contextual"]["last_merge"] = f"{os.path.basename(target)} [{h}]"
    return True, {"ok": True, "target_file": target, "sandbox": msg, "sha256": h, "repaired_code": fixed}
# END MERGE
