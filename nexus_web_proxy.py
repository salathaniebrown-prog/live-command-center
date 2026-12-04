import json, re, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/131.0.0.0 Mobile Safari/537.36"}

def web_suggest(q):
    url = "https://google.com" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=4) as r:
        data = json.loads(r.read().decode("utf-8", errors="ignore"))
        return data[1][:8] if len(data) > 1 else []

def web_search(q):
    url = "https://duckduckgo.com" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=6) as r:
        html = r.read(160000).decode("utf-8", errors="ignore")
    items = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S):
        href, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if "uddg=" in href:
            href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
        if title and href.startswith("http"):
            items.append({"title": title, "url": href})
        if len(items) >= 8:
            break
    return items

def web_pull(target_url):
    if not target_url.startswith(("http://", "https://")):
        target_url = "https://" + target_url
    req = urllib.request.Request(target_url, headers=UA)
    with urllib.request.urlopen(req, timeout=6) as r:
        ctype = r.headers.get("Content-Type", "")
        raw = r.read(65536).decode("utf-8", errors="ignore")
    if "json" in ctype or raw.lstrip().startswith(("{", "[")):
        return {"url": target_url, "type": "JSON", "content": raw[:4000]}
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
    return {"url": target_url, "type": "TEXT", "content": text[:3000]}
# END BLOCK 1
