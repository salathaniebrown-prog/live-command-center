
import os as _os
def _hud_8152_html():
    p = _os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if _os.path.exists(p) else b"<h1>pc_ui.html missing</h1>"
import hashlib, hmac, json, secrets, time
from pathlib import Path

AUTH_FILE = Path.home() / "live-command-center" / "state" / "auth_config.json"

def load_auth():
    if AUTH_FILE.exists():
        try:
            d = json.loads(AUTH_FILE.read_text("utf-8"))
            if d.get("pin") and d.get("secret"): return d
        except Exception: pass
    AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
    d = {"pin": "8152", "secret": secrets.token_hex(24)}
    AUTH_FILE.write_text(json.dumps(d, indent=2), "utf-8")
    return d

CFG = load_auth()

def make_token():
    exp = str(int(time.time()) + 2592000)
    sig = hmac.new(CFG["secret"].encode("utf-8"), exp.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return exp + "." + sig

def check_token(tok):
    if not tok or "." not in tok: return False
    exp, sig = tok.split(".", 1)
    if not exp.isdigit() or int(exp) < int(time.time()): return False
    expected = hmac.new(CFG["secret"].encode("utf-8"), exp.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return hmac.compare_digest(sig, expected)

def is_authorized(handler):
    if handler.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
        return True
    if handler.headers.get("X-Astra-Pin") == CFG["pin"]:
        return True
    cookie = handler.headers.get("Cookie", "")
    for part in cookie.split(";"):
        part = part.strip()
        if part.startswith("astra_tok="):
            if check_token(part.split("=", 1)[1]): return True
    return False

LOGIN_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ASTRA // ACCESS</title>
<style>body{height:100vh;margin:0;display:flex;align-items:center;justify-content:center;background:#04070d;color:#e2eef8;font-family:monospace}
.box{background:#0a1222;border:1px solid #00f0ff;box-shadow:0 0 24px rgba(0,240,255,.25);padding:22px;width:280px;text-align:center}
input{width:100%;padding:8px;margin:12px 0;background:#020408;border:1px solid #173b61;color:#00ff9d;text-align:center;font-size:16px;letter-spacing:4px}
button{width:100%;padding:8px;background:transparent;border:1px solid #00f0ff;color:#00f0ff;cursor:pointer;font-family:inherit;font-weight:bold}
button:hover{background:#00f0ff;color:#04070d}</style></head>
<body><div class="box"><b style="color:#00f0ff;letter-spacing:1.5px">ASTRA // SOVEREIGN HUD</b><div style="font-size:10px;color:#728ca6;margin-top:4px">ENTER ACCESS PIN (30-DAY SESSION)</div>
<input id="pin" type="password" placeholder="****" onkeydown="if(event.key==='Enter')go()">
<button onclick="go()">UNLOCK WORKSPACE</button><div id="msg" style="color:#ff2a85;font-size:10px;margin-top:8px"></div></div>
<script>function go(){fetch("/api/auth",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pin:document.getElementById("pin").value})}).then(function(r){return r.json()}).then(function(d){if(d.ok)location.reload();else document.getElementById("msg").textContent="INVALID PIN"})}</script></body></html>"""
