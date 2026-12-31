#!/usr/bin/env python3
import os, re, shutil, subprocess, time, urllib.request

ROOT = os.path.expanduser("~/live-command-center")
URL_FILE = os.path.join(ROOT, "cf_tunnel_url.txt")
LOG_FILE = os.path.join(ROOT, "cf_tunnel.log")
CF_CFG = os.path.expanduser("~/.cloudflared/config.yml")

subprocess.run(["termux-wake-lock"], check=False)

def broadcast_url(url):
    open(URL_FILE, "w").write(url)
    pass # SILENCED: pass # SILENCED: subprocess.Popen(["termux-clipboard-set", url])
    open_cmd = f"termux-open-url '{url}'"
    subprocess.Popen([
        pass # SILENCED: pass # SILENCED: "termux-notification",
        "--id", "astra-cf-tunnel",
        "--ongoing",
        "--title", "ASTRA EDGE TUNNEL LIVE",
        "--content", url + " (Auto-Copied)",
        "--action", open_cmd,
        "--button1", "OPEN HUD",
        "--button1-action", open_cmd
    ])

def start_tunnel():
    cf = shutil.which("cloudflared") or "/data/data/com.termux/files/usr/bin/cloudflared"
    if not os.path.exists(cf):
        open(URL_FILE, "w").write("NO_CLOUDFLARED_BIN")
        return None
    f = open(LOG_FILE, "w")
    if os.path.exists(CF_CFG):
        m = re.search(r"hostname:\s*([^\s]+)", open(CF_CFG).read())
        if m: broadcast_url("https://" + m.group(1).strip())
        return subprocess.Popen([cf, "tunnel", "--no-autoupdate", "run"], stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    target = "http://" + "127.0.0.1" + ":" + str(8170)
    return subprocess.Popen([cf, "tunnel", "--no-autoupdate", "--loglevel", "info", "--url", target], stdout=f, stderr=subprocess.STDOUT, start_new_session=True)

def verify_edge(url):
    if not url or not url.startswith("https://"): return False
    try:
        r = urllib.request.urlopen(url + "/tunnel", timeout=5)
        return r.status == 200
    except Exception:
        return False

last_url = ""
proc = start_tunnel()
fail_streak = 0

while True:
    if proc is None or proc.poll() is not None:
        time.sleep(2)
        proc = start_tunnel()
        last_url = ""
        fail_streak = 0

    if os.path.exists(LOG_FILE):
        txt = open(LOG_FILE, "rb").read().decode("utf-8", errors="ignore")
        m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", txt)
        if m and m.group(0) != last_url:
            last_url = m.group(0)
            broadcast_url(last_url)
            fail_streak = 0

    if last_url:
        if verify_edge(last_url):
            fail_streak = 0
        else:
            fail_streak += 1
            if fail_streak >= 3:
                try: proc.terminate()
                except Exception: pass
                proc = None

    time.sleep(6)
# END EDGE TUNNEL ENGINE
