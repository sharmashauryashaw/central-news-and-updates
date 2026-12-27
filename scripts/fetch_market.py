#!/usr/bin/env python3
"""Downloads NSE and global prices (Yahoo Finance), runs the daily momentum screen,
back-tests it, and writes site/market.js. Standard library only.

    python3 scripts/fetch_market.py
"""
import json, statistics as st, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))

# The fixed long-term watchlist: 15 sector leaders. Edit here to change it.
WATCH = [
    ("HDFCBANK", "HDFC Bank", "Banking", "India's largest private bank; a read on credit demand and deposits."),
    ("ICICIBANK", "ICICI Bank", "Banking", "Large private lender; compare its margins and bad loans with HDFC Bank's."),
    ("SBIN", "State Bank of India", "Banking", "Largest public-sector bank; tracks government capex and rural credit."),
    ("SUNPHARMA", "Sun Pharma", "Pharma", "Largest Indian drug maker; speciality sales in the US drive it."),
    ("DIVISLAB", "Divi's Laboratories", "Pharma", "Makes active ingredients on contract for global drug companies."),
    ("LT", "Larsen & Toubro", "Manufacturing", "Engineering and infrastructure; its order book shows the capex cycle."),
    ("BEL", "Bharat Electronics", "Manufacturing", "State-owned defence electronics; follows defence orders and indigenisation."),
    ("ULTRACEMCO", "UltraTech Cement", "Manufacturing", "Largest cement maker; moves with housing, roads and fuel costs."),
    ("M&M", "Mahindra & Mahindra", "Auto", "SUVs and tractors; covers both city and rural demand."),
    ("MARUTI", "Maruti Suzuki", "Auto", "Largest carmaker; a read on mass-market consumer spending."),
    ("TCS", "Tata Consultancy Services", "IT services", "Largest IT exporter; sensitive to US budgets, the rupee and AI."),
    ("INFY", "Infosys", "IT services", "Its yearly growth guidance sets the mood for Indian IT."),
    ("RELIANCE", "Reliance Industries", "Energy", "Oil, telecom and retail in one company; a heavy index weight."),
    ("HINDUNILVR", "Hindustan Unilever", "Consumer", "Household staples; shows volume growth and rural recovery."),
    ("BHARTIARTL", "Bharti Airtel", "Telecom", "Mobile and broadband; revenue per user is the number to follow."),
]
# Monitored companies: first those whose main business includes cybersecurity, then IT and
# telecom firms that also sell it. TechD Cybersecurity is left out: the price source has no history for it.
# (symbol with exchange, name, board, FY26 revenue in crore, what it does, what to know, main business?)
CYBER = [
    ("EMUDHRA.NS", "eMudhra", "NSE and BSE", 702, "Digital signatures, identity and encryption. Security made up 76% of its enterprise segment's revenue in FY26.",
     "In October 2026 eight of its certificate keys were found to be guessable. Browsers withdrew trust and the share price fell sharply before recovering.", True),
    ("IVALUE.NS", "iValue Infosolutions", "NSE and BSE", 1056, "Distributes and integrates other firms' security and data-centre products. Cybersecurity was about half of its gross sales in FY26.",
     "It is mainly a distributor, not a maker of security software. Listed in September 2025, so its history is short.", True),
    ("QUICKHEAL.NS", "Quick Heal Technologies", "NSE and BSE", 261, "Antivirus for consumers and Seqrite security software for businesses.",
     "It made a loss in FY26 as consumer antivirus sales fell. The share price more than doubled between 1 and 17 December 2026, then fell about 5% a day for the next five sessions.", True),
    ("TAC.NS", "TAC Infosec", "NSE Emerge (SME)", 57, "Finds and ranks security weaknesses for clients through its own platforms.",
     "It trades on the small-company board, where lots are larger and it can be harder to sell.", True),
    ("SATTRIX.BO", "Sattrix Information Security", "BSE SME", 61, "Monitors and manages security for clients, mostly banks and financial firms.",
     "More than half of its revenue comes from selling and installing other firms' software. Very few shares change hands on many days.", True),
    ("KRATIKAL.BO", "Kratikal Tech", "BSE SME", None, "Sells AI-driven, subscription-based cybersecurity software and services.",
     "Listed in July 2026 at ₹135, so it has too little price history to be ranked yet. Few shares change hands.", True),
    ("TATACOMM.NS", "Tata Communications", "NSE and BSE", 24803, "Runs global networks and cloud services, and sells managed security such as threat detection and response.",
     "Security is one of many services here, so its share price mostly follows the network and digital business.", False),
    ("BBOX.NS", "Black Box", "NSE and BSE", 6322, "Builds and runs IT and data-centre networks, and offers managed threat detection and identity services.",
     "Security is a small part of what it does; data-centre and networking demand matter more.", False),
    ("HAPPSTMNDS.NS", "Happiest Minds", "NSE and BSE", 2315, "IT services firm whose work includes managed security and security monitoring centres.",
     "Security is one of several service lines, so IT spending by overseas clients matters more.", False),
    ("ADSL.NS", "Allied Digital Services", "NSE and BSE", 968, "Manages IT infrastructure, cloud and cybersecurity for companies and cities.",
     "A small company; it doesn't report cybersecurity revenue in the sources checked.", False),
    ("ORIENTTECH.NS", "Orient Technologies", "NSE and BSE", 865, "Sets up and manages IT infrastructure, cloud and cybersecurity for businesses.",
     "Services were about half of FY26 revenue; the rest is mostly reselling equipment.", False),
    ("INSPIRISYS.NS", "Inspirisys Solutions", "NSE and BSE", 476, "IT services, cloud and cybersecurity consulting.",
     "Very few shares change hands, so it can be hard to buy or sell at a fair price.", False),
]
# The wider pool the daily screen chooses from (large, liquid NSE shares).
POOL = {
    "Banking": "HDFCBANK ICICIBANK SBIN KOTAKBANK AXISBANK INDUSINDBK BANKBARODA PNB CANBK FEDERALBNK",
    "Financials": "BAJFINANCE BAJAJFINSV JIOFIN SHRIRAMFIN CHOLAFIN HDFCLIFE SBILIFE PFC RECLTD MUTHOOTFIN",
    "Pharma": "SUNPHARMA DIVISLAB CIPLA DRREDDY LUPIN TORNTPHARM ZYDUSLIFE AUROPHARMA APOLLOHOSP MAXHEALTH",
    "Manufacturing": "LT BEL HAL ABB CUMMINSIND BHEL POLYCAB HAVELLS DIXON ULTRACEMCO GRASIM AMBUJACEM SHREECEM PIDILITIND",
    "Auto": "M&M MARUTI BAJAJ-AUTO EICHERMOT HEROMOTOCO TVSMOTOR BOSCHLTD MOTHERSON ASHOKLEY",
    "IT services": "TCS INFY HCLTECH WIPRO TECHM PERSISTENT COFORGE LTM",
    "Energy": "RELIANCE ONGC IOC BPCL GAIL COALINDIA NTPC POWERGRID TATAPOWER ADANIGREEN ADANIPOWER JSWENERGY",
    "Metals": "TATASTEEL JSWSTEEL HINDALCO JINDALSTEL NMDC SAIL HINDZINC",
    "Consumer": "HINDUNILVR ITC NESTLEIND BRITANNIA TATACONSUM DABUR GODREJCP VBL TITAN TRENT DMART ASIANPAINT INDHOTEL",
    "Telecom": "BHARTIARTL INDUSTOWER",
    "Infrastructure": "ADANIPORTS ADANIENT DLF LODHA GODREJPROP INDIGO CONCOR",
}
INDICES = [("^NSEI", "Nifty 50", ""), ("^BSESN", "Sensex", ""), ("^NSEBANK", "Bank Nifty", ""),
           ("^INDIAVIX", "India VIX", ""), ("INR=X", "US dollar", "₹"), ("BZ=F", "Brent crude", "$"),
           ("GC=F", "Gold (oz)", "$"), ("^GSPC", "S&P 500", ""), ("^IXIC", "Nasdaq", ""),
           ("^N225", "Nikkei 225", ""), ("^FTSE", "FTSE 100", ""), ("BTC-USD", "Bitcoin", "$")]
CYBER_PARTS = [("3-month return", .30), ("Trend", .25), ("Steadiness", .20), ("1-month return", .15), ("Ease of trading", .10)]
PARTS = [("3-month return", .30), ("1-month return", .25), ("Trend", .20), ("Volume surge", .15), ("Day's move", .10)]


def fetch(sym, rng):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d" % (urllib.parse.quote(sym), rng)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            r = json.load(urllib.request.urlopen(req, timeout=25))["chart"]["result"][0]
            q, off = r["indicators"]["quote"][0], r["meta"]["gmtoffset"]
            rows = []
            for i, t in enumerate(r["timestamp"]):
                o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
                if None in (o, h, l, c):
                    continue
                d = datetime.fromtimestamp(t + off, timezone.utc).strftime("%Y-%m-%d")
                row = [d, round(o, 2), round(h, 2), round(l, 2), round(c, 2), v or 0]
                if rows and rows[-1][0] == d:
                    rows[-1] = row
                else:
                    rows.append(row)
            return rows
        except Exception as e:
            err = e
            time.sleep(1.5 * (attempt + 1))
    print("  skipped", sym, err)
    return None


def rsi(c, n=14):
    g = [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    s = [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    a, b = sum(g[:n]) / n, sum(s[:n]) / n
    for i in range(n, len(g)):
        a, b = (a * (n - 1) + g[i]) / n, (b * (n - 1) + s[i]) / n
    return 100.0 if b == 0 else 100 - 100 / (1 + a / b)


def ret(c, n):
    return (c[-1] / c[-1 - n] - 1) * 100 if len(c) > n else None


def metrics(rows):
    c, v = [r[4] for r in rows], [r[5] for r in rows]
    avgv = st.mean(v[-21:-1]) or 1
    m50, m200 = st.mean(c[-50:]), st.mean(c[-200:])
    day = [c[i] / c[i - 1] - 1 for i in range(len(c) - 60, len(c))]
    return {"price": c[-1], "d1": ret(c, 1), "w1": ret(c, 5), "m1": ret(c, 21), "m3": ret(c, 63),
            "y1": ret(c, 248), "y3": ret(c, 744), "relvol": v[-1] / avgv, "rsi": rsi(c[-250:]),
            "m50": m50, "m200": m200, "hi": max(r[2] for r in rows[-250:]), "lo": min(r[3] for r in rows[-250:]),
            "vol": st.stdev(day) * 250 ** .5 * 100, "value": c[-1] * v[-1] / 1e7}


def screen(pool, date):
    """Top 10 on `date`, using nothing after that date."""
    M = {}
    for s, rows in pool.items():
        sub = [r for r in rows if r[0] <= date]
        if len(sub) < 210 or sub[-1][0] != date:
            continue
        c = [r[4] for r in sub[-70:]]
        if any(abs(c[i] / c[i - 1] - 1) > .22 for i in range(1, len(c))):
            continue  # demerger or bad tick would distort the returns
        M[s] = metrics(sub[-260:])
    if len(M) < 30:
        return [], M
    def rank(f):
        order = sorted(M, key=lambda s: f(M[s]))
        return {s: i / (len(order) - 1) * 100 for i, s in enumerate(order)}
    cols = [rank(lambda m: m["m3"]), rank(lambda m: m["m1"]),
            rank(lambda m: m["price"] / m["m50"] + m["price"] / m["m200"]),
            rank(lambda m: m["relvol"]), rank(lambda m: m["d1"])]
    out = []
    for s, m in M.items():
        if m["price"] < m["m50"] or m["m50"] < m["m200"] or m["rsi"] > 75:
            continue
        p = [col[s] for col in cols]
        out.append((sum(x * w for x, (_, w) in zip(p, PARTS)), s, p))
    return sorted(out, reverse=True)[:10], M


def cyber_screen(data, date):
    """Every monitored cybersecurity company that can be ranked on `date`, best first, and why others can't."""
    M, out = {}, []
    for s, rows in data.items():
        sub = [r for r in rows or [] if r[0] <= date]
        c = [r[4] for r in sub[-64:]]
        traded = st.median(r[4] * r[5] / 1e7 for r in sub[-60:]) if sub else 0
        if not sub or sub[-1][0] != date:
            out.append((s, "did not trade that day"))
        elif len(sub) < 200:
            out.append((s, "listed for under 200 sessions"))
        elif traded < 1:
            out.append((s, "under ₹1 crore traded a day"))
        elif sub[-1][2] == sub[-1][3]:
            out.append((s, "price was stuck at one level all day"))
        elif any(abs(c[i] / c[i - 1] - 1) > .22 for i in range(1, len(c))):
            out.append((s, "a one-day jump distorts its returns"))
        else:
            m = metrics(sub[-260:])
            if m["rsi"] > 75:
                out.append((s, "overheated after a fast rise"))
            else:
                M[s] = {**m, "traded": traded}
    if len(M) < 2:
        return [], out
    def rank(f):
        order = sorted(M, key=lambda s: f(M[s]))
        return {s: i / (len(order) - 1) * 100 for i, s in enumerate(order)}
    cols = [rank(lambda m: m["m3"]), rank(lambda m: m["price"] / m["m50"] + m["price"] / m["m200"]),
            rank(lambda m: -m["vol"]), rank(lambda m: m["m1"]), rank(lambda m: m["traded"])]
    ranked = [(sum(col[s] * w for col, (_, w) in zip(cols, CYBER_PARTS)), s, [col[s] for col in cols], M[s]) for s in M]
    return sorted(ranked, key=lambda r: (-r[0], r[1])), out


def cyber_top(got, nifty, date):
    """The day's top five, how it moved since the session before, and a 60-session check of the rule."""
    data = {c[0].split(".")[0]: got.get(c[0]) for c in CYBER}
    name = {c[0].split(".")[0]: c[1] for c in CYBER}
    days = [r[0] for r in nifty if r[0] <= date][-61:]
    lists = {d: cyber_screen(data, d) for d in days}
    ranked, out = lists[date]
    before = [r[1] for r in lists[days[-2]][0][:5]]
    close = {s: {r[0]: r[4] for r in rows or []} for s, rows in data.items()}
    idx, top, every, n = {r[0]: r[4] for r in nifty}, 1, 1, 0
    for a, b in zip(days, days[1:]):
        g = [close[r[1]][b] / close[r[1]][a] - 1 for r in lists[a][0] if b in close[r[1]]]
        five = [close[r[1]][b] / close[r[1]][a] - 1 for r in lists[a][0][:5] if b in close[r[1]]]
        if five:
            top, every, n = top * (1 + st.mean(five)), every * (1 + st.mean(g)), n + 1
    rows = [{"s": s, "score": round(sc, 1), "parts": [round(x) for x in p], "up": m["price"] > m["m50"],
             "was": before.index(s) + 1 if s in before else None} for sc, s, p, m in ranked[:5]]
    now = [r["s"] for r in rows]
    return {"date": date, "parts": CYBER_PARTS, "rows": rows, "gone": [name[s] for s in before if s not in now],
            "rest": [name[r[1]] for r in ranked[5:]], "out": [[name[s], w] for s, w in out], "ranked": len(ranked),
            "bt": {"n": n, "top": round((top - 1) * 100, 1), "all": round((every - 1) * 100, 1),
                   "nifty": round((idx[days[-1]] / idx[days[0]] - 1) * 100, 1)}}


def market_open(last):
    now = datetime.now(IST)
    return last == now.strftime("%Y-%m-%d") and now.weekday() < 5 and now.hour * 60 + now.minute < 15 * 60 + 45


def with_averages(rows, n):
    c = [r[4] for r in rows]
    avg = lambda i, k: round(st.mean(c[i + 1 - k:i + 1]), 2) if i + 1 >= k else None
    return [rows[i] + [avg(i, 50), avg(i, 200)] for i in range(max(0, len(rows) - n), len(rows))]


def clean(m):
    return {k: (None if v is None else round(v, 2)) for k, v in m.items()}


def main():
    sector = {s: k for k, v in POOL.items() for s in v.split()}
    watch = [w[0] for w in WATCH]
    jobs = [(s + ".NS", "5y" if s in watch else "2y") for s in sector] + [(i[0], "1y") for i in INDICES] + [(c[0], "5y") for c in CYBER]
    with ThreadPoolExecutor(6) as ex:
        got = dict(zip([j[0] for j in jobs], ex.map(lambda j: fetch(*j), jobs)))
    pool = {s: got[s + ".NS"] for s in sector if got.get(s + ".NS")}
    nifty = got["^NSEI"]
    if not nifty or len(pool) < 60 or any(w not in pool for w in watch):
        raise SystemExit("Too much data missing; site/market.js left unchanged.")
    days = [r[0] for r in nifty]
    last = max(set(r[-1][0] for r in pool.values()), key=[r[-1][0] for r in pool.values()].count)
    is_open = market_open(last)
    # While the market is open, the list stays the one chosen at the previous close.
    pick_date = max(r[0] for r in pool[watch[0]] if r[0] < last) if is_open else last
    picks, _ = screen(pool, pick_date)
    M = {s: metrics(rows[-260:]) for s, rows in pool.items() if rows[-1][0] == last and len(rows) > 210}
    picks = [p for p in picks if p[1] in M]

    # Back-test: pick at each close, hold to the next close, compare with Nifty 50.
    idx = {r[0]: r[4] for r in nifty}
    closes = {s: {r[0]: r[4] for r in rows} for s, rows in pool.items()}
    bt, use = [], [d for d in days if d <= pick_date][-61:]
    for a, b in zip(use, use[1:]):
        p, _ = screen(pool, a)
        g = [closes[s][b] / closes[s][a] - 1 for _, s, _ in p if b in closes[s]]
        if g:
            bt.append([b, round(st.mean(g) * 100, 3), round((idx[b] / idx[a] - 1) * 100, 3), [s for _, s, _ in p]])

    names = {}
    for s in [p[1] for p in picks]:
        try:
            u = "https://query1.finance.yahoo.com/v8/finance/chart/%s.NS?range=1d&interval=1d" % urllib.parse.quote(s)
            m = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))
            names[s] = m["chart"]["result"][0]["meta"].get("longName", s).replace(" Limited", "").replace(" Ltd", "")
        except Exception:
            names[s] = s
    out = {
        "asOf": last, "open": is_open, "pickDate": pick_date, "built": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"), "poolSize": len(M), "parts": PARTS,
        "indices": [{"id": i, "name": n, "unit": u, "date": got[i][-1][0], "last": got[i][-1][4],
                     "chg": round(ret([r[4] for r in got[i]], 1), 2), "series": [[r[0], r[4]] for r in got[i][-250:]]}
                    for i, n, u in INDICES if got.get(i)],
        "watch": [{"s": s, "name": n, "sector": k, "why": w, **clean(metrics(pool[s])),
                   "ohlc": with_averages(pool[s], 250), "long": [[r[0], r[4]] for r in pool[s][::5]] + [[pool[s][-1][0], pool[s][-1][4]]]}
                  for s, n, k, w in WATCH],
        "cyber": [{"s": y.split(".")[0], "name": n, "sector": "Cybersecurity", "board": b, "main": x, "rev": r, "why": w, "note": k, "date": got[y][-1][0],
                   "traded": round(st.median(q[4] * q[5] / 1e7 for q in got[y][-60:]), 2), **clean(metrics(got[y])),
                   "ohlc": with_averages(got[y], 250), "long": [[q[0], q[4]] for q in got[y][::5]] + [[got[y][-1][0], got[y][-1][4]]]}
                  for y, n, b, r, w, k, x in CYBER if got.get(y) and len(got[y]) > 100],
        "cyberTop": cyber_top(got, nifty, pick_date),
        "picks": [{"s": s, "name": names[s], "sector": sector[s], "score": round(sc, 1), "parts": [round(x) for x in p],
                   **clean(M[s]), "since": round((M[s]["price"] / closes[s][pick_date] - 1) * 100, 2),
                   "ohlc": with_averages(pool[s], 125)} for sc, s, p in picks],
        "map": [{"s": s, "sector": sector[s], "d1": round(m["d1"], 2), "w1": round(m["w1"], 2), "m1": round(m["m1"], 2),
                 "value": round(m["value"], 1), "price": m["price"]} for s, m in M.items()],
        "backtest": bt,
    }
    tmp = ROOT / "data" / "market.tmp"
    tmp.write_text("window.MARKET=" + json.dumps(out, separators=(",", ":"), ensure_ascii=False) + ";\n")
    tmp.replace(ROOT / "site" / "market.js")
    print("As of", last, "open" if is_open else "closed", "| pool", len(M), "| picks", [p[1] for p in picks], "| cyber", len(out["cyber"]), [r["s"] for r in out["cyberTop"]["rows"]])


if __name__ == "__main__":
    main()
