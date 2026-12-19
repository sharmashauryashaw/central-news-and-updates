#!/usr/bin/env python3
"""Downloads the licensed photos listed in data/photo_picks.json from Wikimedia Commons, shrinks
them with macOS sips, and writes site/img/*.jpg and site/photos.js (credits)."""
import json, re, subprocess, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
raw, img = ROOT / "data" / "photos_raw", ROOT / "site" / "img"
raw.mkdir(exist_ok=True); img.mkdir(exist_ok=True)
picks, credits = json.loads((ROOT / "data" / "photo_picks.json").read_text()), {}
for k, p in picks.items():
    assert p["dl"].startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/"))
    f = raw / (k + ".jpg")
    if not f.exists() and not (img / f.name).exists():
        for _ in range(4):
            try:
                b = urllib.request.urlopen(urllib.request.Request(p["dl"], headers={"User-Agent": "photo-search-script/1.0"}), timeout=60).read()
                break
            except urllib.error.HTTPError as e:
                if e.code != 429: raise
                time.sleep(min(60, int(e.headers.get("Retry-After") or 10)))
        else:
            raise SystemExit("rate limited at " + k + "; run again later")
        assert b[:3] == b"\xff\xd8\xff", k + " is not a JPEG"
        f.write_bytes(b)
    wide = "/1920px-" in p["dl"]
    if not (img / f.name).exists(): subprocess.run(["sips", "-Z", "1600" if wide else "800", "-s", "format", "jpeg", "-s", "formatOptions", "68" if wide else "72",
                    str(f), "--out", str(img / f.name)], check=True, stdout=subprocess.DEVNULL)
    by = re.sub(r"\s+", " ", p["by"]).replace("_imkiran", "").strip()
    credits[k] = {"by": by, "lic": p["lic"], "page": p["page"], "title": re.sub(r"^File:|\.jpe?g$", "", p["title"], flags=re.I)}
(ROOT / "site" / "photos.js").write_text("window.PHOTOS=" + json.dumps(credits, ensure_ascii=False, indent=1) + ";\n")
print(len(credits), "photos,", sum(f.stat().st_size for f in img.iterdir()) // 1024, "KB")
