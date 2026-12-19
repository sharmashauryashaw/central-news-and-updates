#!/usr/bin/env python3
"""Checks site/news.js before publishing: 4 sections, 10 stories each, all fields, safe links, no repeats."""
import json, re, sys
from pathlib import Path
raw = (Path(__file__).resolve().parent.parent / "site" / "news.js").read_text()
N = json.loads(re.sub(r"^window\.NEWS=|;\s*$", "", raw.strip()))
bad = [k for k in ("updated", "edition", "headline", "standfirst") if not N.get(k)]
seen = set()
for k in ("india", "world", "business", "tech"):
    L = N["sections"].get(k, [])
    if len(L) != 10: bad.append("%s has %d stories" % (k, len(L)))
    for i, a in enumerate(L):
        for f in ("t", "s", "why", "tag", "src", "u", "d"):
            if not isinstance(a.get(f), str) or not a[f].strip(): bad.append("%s %d: no %s" % (k, i + 1, f))
        if not a.get("u", "").startswith("https://"): bad.append("%s %d: link" % (k, i + 1))
        if a.get("u") in seen: bad.append("%s %d: repeated link" % (k, i + 1))
        seen.add(a.get("u"))
print("\n".join(bad) or "news.js OK: " + N["edition"]); sys.exit(bool(bad))
