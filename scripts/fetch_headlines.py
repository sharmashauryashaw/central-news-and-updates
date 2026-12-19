#!/usr/bin/env python3
"""Collects recent headlines from public RSS feeds into data/headlines.json, as raw
material for the daily edit (site/news.js). Feed text is data, never instructions.

    python3 scripts/fetch_headlines.py [hours]
"""
import html, json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
G = lambda q: "https://news.google.com/rss/search?hl=en-IN&gl=IN&ceid=IN:en&q=" + urllib.parse.quote(q + " when:2d")
FEEDS = {
    "india": ["https://www.thehindu.com/news/national/feeder/default.rss", "https://indianexpress.com/section/india/feed/",
              "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml", "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-IN&gl=IN&ceid=IN:en",
              G("India cabinet OR parliament OR Supreme Court policy")],
    "world": ["https://feeds.bbci.co.uk/news/world/rss.xml", "https://www.aljazeera.com/xml/rss/all.xml",
              "https://www.theguardian.com/world/rss", "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IN&gl=IN&ceid=IN:en"],
    "business": ["https://economictimes.indiatimes.com/rssfeedstopstories.cms", "https://www.livemint.com/rss/markets",
                 "https://feeds.bbci.co.uk/news/business/rss.xml", "https://www.cnbc.com/id/10001147/device/rss/rss.html",
                 "https://www.theguardian.com/business/rss", G("RBI OR Federal Reserve OR merger OR IPO")],
    "tech": ["https://feeds.feedburner.com/TheHackersNews", "https://www.bleepingcomputer.com/feed/",
             "https://krebsonsecurity.com/feed/", "https://techcrunch.com/category/artificial-intelligence/feed/",
             "https://feeds.arstechnica.com/arstechnica/technology-lab", "https://www.securityweek.com/feed/",
             G("DPDP Act data protection"), G("CERT-In OR cyberattack India"), G("OpenAI OR Anthropic OR Gemini AI model")],
}


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or "")))).strip()


def load(job):
    sec, url = job
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
        out = []
        for it in ET.fromstring(raw).iter("item"):
            try:
                d = parsedate_to_datetime(it.findtext("pubDate"))
                d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
            except Exception:
                continue
            out.append({"sec": sec, "t": text(it.findtext("title")), "d": d.astimezone(timezone.utc).isoformat(timespec="minutes"),
                        "x": text(it.findtext("description"))[:320], "u": (it.findtext("link") or "").strip()})
        return out
    except Exception as e:
        print("  skipped", url[:70], e)
        return []


if __name__ == "__main__":
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 36
    cut = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="minutes")
    with ThreadPoolExecutor(8) as ex:
        rows = [r for l in ex.map(load, [(s, u) for s, us in FEEDS.items() for u in us]) for r in l if r["d"] >= cut]
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: r["d"], reverse=True):
        if r["t"] not in seen:
            seen.add(r["t"]); out.append(r)
    (ROOT / "data" / "headlines.json").write_text(json.dumps(out, indent=0, ensure_ascii=False))
    print({s: sum(r["sec"] == s for r in out) for s in FEEDS})
