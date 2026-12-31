import importlib.util, io, py_compile, traceback
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from vm_index import SCAN_ROOTS

def find_target(name):
    for root in SCAN_ROOTS:
        p = root / name
        if p.is_file():
            return p
    return None

def run_module(target):
    path = find_target(target)
    if not path:
        return {"ok": False, "error": f"Not found: {target}"}
    if path.suffix != ".py":
        return {"ok": True, "target": target, "type": path.suffix, "bytes": path.stat().st_size}
    buf = io.StringIO()
    try:
        py_compile.compile(str(path), doraise=True)
        spec = importlib.util.spec_from_file_location(path.stem, str(path))
        mod = importlib.util.module_from_spec(spec)
        with redirect_stdout(buf), redirect_stderr(buf):
            spec.loader.exec_module(mod)
            for fn in ("vm_entry", "health", "status"):
                if callable(getattr(mod, fn, None)):
                    res = getattr(mod, fn)()
                    return {"ok": True, "target": target, "fn": fn, "ret": str(res)[:200], "out": buf.getvalue()[:300]}
        return {"ok": True, "target": target, "loaded": True, "out": buf.getvalue()[:300]}
    except Exception as e:
        return {"ok": False, "target": target, "error": str(e), "trace": traceback.format_exc()[-240:]}
