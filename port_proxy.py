import urllib.request, urllib.error

def forward_request(handler, method):
    parts = handler.path.split("/", 3)
    if len(parts) < 3 or not parts[2].isdigit():
        handler._send(400, {"ok": False, "error": "Invalid proxy port"})
        return
    port = int(parts[2])
    sub = "/" + parts[3] if len(parts) > 3 else "/"
    target = "http" + "://127.0.0.1:" + str(port) + sub
    length = int(handler.headers.get("Content-Length", 0))
    body = handler.rfile.read(length) if length > 0 else None
    req = urllib.request.Request(target, data=body, method=method)
    for k in ("Content-Type", "Accept", "Authorization"):
        if handler.headers.get(k):
            req.add_header(k, handler.headers.get(k))
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "text/html; charset=utf-8")
            if "text/html" in ctype:
                txt = raw.decode("utf-8", "ignore")
                prefix = "/p/" + str(port) + "/"
                txt = txt.replace('href="/', 'href="' + prefix).replace('src="/', 'src="' + prefix).replace("fetch('/", "fetch('" + prefix).replace('fetch("/', 'fetch("' + prefix)
                raw = txt.encode("utf-8")
            handler._send(resp.getcode(), raw, ctype)
    except urllib.error.HTTPError as e:
        handler._send(e.code, e.read(), e.headers.get("Content-Type", "text/plain"))
    except Exception as e:
        handler._send(502, {"ok": False, "port": port, "error": str(e)})
