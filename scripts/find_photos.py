#!/usr/bin/env python3
"""Finds free-to-use story photos on Wikimedia Commons and adds them to the dashboard's library.

    python3 scripts/find_photos.py list                  photos already in the library
    python3 scripts/find_photos.py search KEY "QUERY"    saves up to 6 small previews in data/photo_try/
    python3 scripts/find_photos.py add KEY NUMBER        adds one preview to site/img and the credits
    python3 scripts/find_photos.py prune                 drops the oldest added photos when the library is full

Only JPEGs from Wikimedia hosts under public domain, CC0, CC BY or CC BY-SA licences are accepted."""
import html, json, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TRY, PICKS, IMG = ROOT / "data" / "photo_try", ROOT / "data" / "photo_picks.json", ROOT / "site" / "img"
HOSTS = ("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")
LICENCE = re.compile(r"(CC0|Public domain|CC BY(-SA)? \d\.\d)( [a-z]{2,3})?$", re.I)
PER_DAY, KEEP = 24, 180      # new photos a day, and the most kept in the library
MAX_BYTES = 3_000_000

def get(url):
    for _ in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "photo-search-script/1.0"}), timeout=40).read(MAX_BYTES + 1)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            time.sleep(min(60, int(e.headers.get("Retry-After") or 8)))
    sys.exit("Wikimedia is busy; try again later")

def key_ok(k):
    if not re.fullmatch(r"[a-z][a-z0-9]{1,23}", k): sys.exit("KEY must be 2 to 24 lower-case letters or digits, starting with a letter")

def search(k, q):
    key_ok(k)
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", generator="search",
        gsrsearch=q + " filetype:bitmap filew:>1200", gsrnamespace=6, gsrlimit=40, prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=330))
    for _ in range(8):
        d = json.loads(get(u))
        if "error" not in d: break
        time.sleep(4)
    else: sys.exit("Wikimedia search is busy; try again later")
    L = []
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"]):
        i = (p.get("imageinfo") or [{}])[0]; m = i.get("extmetadata", {})
        val = lambda f: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(m.get(f, {}).get("value", "")))).strip()
        lic, thumb = val("LicenseShortName"), i.get("thumburl", "")
        if i.get("mime") != "image/jpeg" or not LICENCE.match(lic) or not thumb.startswith(HOSTS): continue
        if not 1.2 < i["width"] / i["height"] < 2.3 or not re.search(r"/\d+px-", thumb): continue
        L.append(dict(title=p["title"], thumb=thumb, page=i["descriptionurl"], url=i["url"], lic=lic, by=val("Artist")[:80] or "Unknown",
                      year=val("DateTimeOriginal")[:20], dl=re.sub(r"/\d+px-", "/960px-", thumb)))
        if len(L) == 6: break
    TRY.mkdir(exist_ok=True)
    for f in TRY.glob(k + "-*"): f.unlink()
    (TRY / (k + "-list.json")).write_text(json.dumps(L, indent=1))
    for n, x in enumerate(L):
        (TRY / f"{k}-{n}.jpg").write_bytes(get(x["thumb"]))
        print(f"{n}  data/photo_try/{k}-{n}.jpg  {x['title'][5:90]}  [{x['year']}]  {x['lic']}")
        time.sleep(.3)
    if not L: print("No usable photos; try simpler words")

def add(k, n):
    key_ok(k); picks = json.loads(PICKS.read_text()); today = date.today().isoformat()
    if k in picks: sys.exit(k + " is already in the library")
    if sum(p.get("added") == today for p in picks.values()) >= PER_DAY: sys.exit(f"Daily limit of {PER_DAY} new photos reached; use the library")
    x = json.loads((TRY / (k + "-list.json")).read_text())[int(n)]
    if any(p["page"] == x["page"] for p in picks.values()): sys.exit("That photo is already in the library")
    before = PICKS.read_text()
    picks[k] = {**x, "added": today}; PICKS.write_text(json.dumps(picks, indent=1))
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_photos.py")], capture_output=True, text=True)
    shutil.rmtree(ROOT / "data" / "photos_raw", ignore_errors=True)
    if r.returncode or not (IMG / (k + ".jpg")).exists():
        PICKS.write_text(before); sys.exit("Not added: " + (r.stderr.strip().splitlines() or ["download failed"])[-1])
    print("Added", k, "by", x["by"], "|", x["lic"], "|", r.stdout.strip())

def prune():
    picks = json.loads(PICKS.read_text()); news = (ROOT / "site" / "news.js").read_text()
    used = set(re.findall(r'"img":\s*"([a-z0-9]+)"', news))
    old = sorted((p["added"], k) for k, p in picks.items() if p.get("added") and k not in used)
    gone = [k for _, k in old[:max(0, len(picks) - KEEP)]]
    for k in gone:
        picks.pop(k); (IMG / (k + ".jpg")).unlink(missing_ok=True)
    if gone:
        PICKS.write_text(json.dumps(picks, indent=1)); subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_photos.py")], check=True)
    shutil.rmtree(TRY, ignore_errors=True); shutil.rmtree(ROOT / "data" / "photos_raw", ignore_errors=True)
    print("Removed:", " ".join("img/" + k + ".jpg" for k in gone) or "nothing")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["list"]: print("\n".join(f"{k}: {re.sub(r'^File:|.jpe?g$', '', p['title'], flags=re.I)[:80]}" for k, p in json.loads(PICKS.read_text()).items()))
    elif a[:1] == ["search"] and len(a) == 3: search(a[1], a[2])
    elif a[:1] == ["add"] and len(a) == 3: add(a[1], a[2])
    elif a == ["prune"]: prune()
    else: sys.exit(__doc__)
