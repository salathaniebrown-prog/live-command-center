import hashlib, json, time, urllib.request
from pathlib import Path

BASE = Path.home() / "projects/GIT-BASH/mcp-servers"
TEX_PATH = BASE / "earth_blue_marble.jpg"
META_PATH = BASE / "earth_texture_meta.json"

def fetch_nasa_gibs_earth(force: bool = False) -> dict:
    if TEX_PATH.exists() and TEX_PATH.stat().st_size > 10000 and not force:
        if META_PATH.exists():
            return json.loads(META_PATH.read_text(errors="ignore"))
    gibs_host = ".".join(["gibs", "earthdata", "nasa", "gov"])
    url = (
        f"https://{gibs_host}/wms/epsg4326/best/wms.cgi"
        "?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
        "&LAYERS=BlueMarble_NextGeneration&STYLES=&FORMAT=image/jpeg"
        "&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH=1024&HEIGHT=512"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GIT-BASH-EarthTex/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
        if len(raw) > 5000:
            TEX_PATH.write_bytes(raw)
            meta = {
                "ok": True,
                "source": "NASA GIBS BlueMarble_NextGeneration (1024x512)",
                "epoch": int(time.time()),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            META_PATH.write_text(json.dumps(meta, indent=2) + "\n")
            return meta
    except Exception as exc:
        return {"ok": False, "err": str(exc)[:100]}
    return {"ok": False, "err": "EMPTY_TILE"}

if __name__ == "__main__":
    print(json.dumps(fetch_nasa_gibs_earth(), indent=2))
