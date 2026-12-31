import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.py"
txt = p.read_text()

if "/api/v13/hypermesh_bridge" not in txt:
    bridge_fn = '''
def v425_handle_get(path):
    if path != "/api/v13/hypermesh_bridge":
        return None
    import urllib.request, json, time
    payload = {
        "ok": True,
        "source": "localhost:8325",
        "ts": time.strftime("%H:%M:%S"),
        "aeci": {"index": "818.7", "mode": "ASL-3 AUTONOMOUS", "weights": "70B NF4 (548MB)", "cluster": "30/30 // 94%"},
        "trinav": {"stealth": "6/6 LOCK // TRE 0.32mm", "tcp": "15.04, -29.6, 112.71 mm", "vcf": "18.5mm (+6.7 deg)", "haptic": "16N // CEMENT 2.4cc"},
        "sonar": {"status": "LOCAL-SONAR [17314|DC]", "prefetch": "NF4 block-quant + UVM prefetch (548MB)", "ref": "arxiv.org/abs/2305.14314"}
    }
    for ep in ("http://localhost:8325/api/v396/htop7", "http://localhost:8325/api/state", "http://localhost:8325/"):
        try:
            with urllib.request.urlopen(ep, timeout=0.6) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                payload["live_8325"] = True
                if raw.strip().startswith("{"):
                    payload["raw"] = json.loads(raw)
                break
        except Exception:
            continue
    return 200, json.dumps(payload)
'''
    txt = txt.replace("class ", bridge_fn + "\nclass ", 1)
    hook = '''
        _v425_res = v425_handle_get(parsed.path)
        if _v425_res is not None:
            self.send_response(_v425_res[0])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_v425_res[1].encode())
            return
'''
    txt = txt.replace("parsed = urllib.parse.urlparse(self.path)", "parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    p.write_text(txt)
    print("PATCHED_BACKEND_V425")
else:
    print("ALREADY_PATCHED_BACKEND_V425")
