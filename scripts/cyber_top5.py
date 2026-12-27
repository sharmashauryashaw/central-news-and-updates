#!/usr/bin/env python3
"""Prints today's top five from the monitored cybersecurity companies. Changes no files.

    python3 scripts/cyber_top5.py
"""
from concurrent.futures import ThreadPoolExecutor
import fetch_market as fm


def main():
    jobs = [(c[0], "2y") for c in fm.CYBER] + [("^NSEI", "1y")]
    with ThreadPoolExecutor(6) as ex:
        got = dict(zip([j[0] for j in jobs], ex.map(lambda j: fm.fetch(*j), jobs)))
    nifty = got.pop("^NSEI")
    if not nifty or sum(bool(r) for r in got.values()) < 8:
        raise SystemExit("Too much data missing; no ranking today.")
    last, is_open = nifty[-1][0], fm.market_open(nifty[-1][0])
    date = nifty[-2][0] if is_open else last
    t = fm.cyber_top(got, nifty, date)
    info = {c[0].split(".")[0]: c for c in fm.CYBER}
    print("Ranked at the close of", date, "| market open now" if is_open else "| market closed")
    for i, r in enumerate(t["rows"], 1):
        c, m = info[r["s"]], fm.metrics([x for x in got[info[r["s"]][0]] if x[0] <= date])
        was = "new" if r["was"] is None else "was %d" % r["was"]
        print(f"{i}. {c[1]} ({r['s']}, {c[2]}) score {r['score']:.0f}, {was}; close Rs {m['price']:.2f}, day {m['d1']:+.1f}%, "
              f"1m {m['m1']:+.1f}%, 3m {m['m3']:+.1f}%, volatility {m['vol']:.0f}%; {'above' if r['up'] else 'BELOW'} 50-day average; "
              f"cybersecurity is {'the main business' if c[6] else 'one of several businesses'}")
        print("   Know:", c[5])
    print("Dropped out of the top five:", ", ".join(t["gone"]) or "none")
    print("Ranked lower:", ", ".join(t["rest"]) or "none")
    for s, why in t["out"]:
        print("Left out:", s, "-", why)
    b = t["bt"]
    print(f"Past {b['n']} sessions, before costs: top five {b['top']:+.1f}%, all monitored {b['all']:+.1f}%, Nifty 50 {b['nifty']:+.1f}%")


if __name__ == "__main__":
    main()
