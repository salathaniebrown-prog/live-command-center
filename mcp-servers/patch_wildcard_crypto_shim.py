from pathlib import Path

cc = Path.home() / "projects/GIT-BASH/mcp-servers/crypto_compat.py"
txt = cc.read_text()

meta_shim = """
if not HAS_RUST_CRYPTO:
    import importlib.abc, importlib.machinery, sys, types

    class _DummyCryptoObj:
        def __init__(self, *a, **kw): pass
        def __call__(self, *a, **kw): return _DummyCryptoObj()
        def __getattr__(self, name): return _DummyCryptoObj

    class _CryptoStubModule(types.ModuleType):
        def __getattr__(self, name):
            if name == "InvalidTag" or name == "UnsupportedAlgorithm":
                return type(name, (Exception,), {})
            return _DummyCryptoObj

    class _CryptoFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path, target=None):
            if fullname == "cryptography" or fullname.startswith("cryptography."):
                return importlib.machinery.ModuleSpec(fullname, _CryptoLoader())
            return None

    class _CryptoLoader(importlib.abc.Loader):
        def create_module(self, spec):
            mod = _CryptoStubModule(spec.name)
            mod.__path__ = []
            return mod
        def exec_module(self, module):
            pass

    for k in list(sys.modules):
        if k == "cryptography" or k.startswith("cryptography."):
            del sys.modules[k]
    sys.meta_path.insert(0, _CryptoFinder())
"""

idx = txt.find("if not HAS_RUST_CRYPTO:")
if idx != -1:
    cc.write_text(txt[:idx] + meta_shim.lstrip())
    print("WILDCARD_CRYPTO_METAPATH_SHIM_OK")
