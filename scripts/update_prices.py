"""Monthly price update: append new daily closes to data/prices/*.csv, then rebuild the site.

Fetches every series listed in data/benchmarks.json from Yahoo Finance's public chart endpoint
(no key, no cost). Existing rows are kept; only dates after the last stored date are added.

Run:    python scripts/update_prices.py            (normal monthly run, last 3 months)
        python scripts/update_prices.py --range 5y (rebuild a missing series from scratch)
"""
import csv
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRICES = ROOT / "data" / "prices"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def fetch(symbol, rng):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol)}?range={rng}&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research dashboard monthly update)"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)["chart"]["result"][0]
            break
        except Exception as e:  # rate limits happen; back off and retry
            if attempt == 3:
                raise RuntimeError(f"{symbol}: {e}")
            time.sleep(5 * (attempt + 1))
    q = res["indicators"]["quote"][0]["close"]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q
    rows = []
    for t, c, a in zip(res["timestamp"], q, adj):
        if c is None:
            continue
        d = dt.datetime.fromtimestamp(t, IST).date().isoformat()
        rows.append((d, round(c, 2), round(a if a is not None else c, 2)))
    return rows


def main():
    rng = sys.argv[sys.argv.index("--range") + 1] if "--range" in sys.argv else "3mo"
    series = json.loads((ROOT / "data" / "benchmarks.json").read_text())
    today = dt.datetime.now(IST).date().isoformat()
    for name, meta in series.items():
        path = PRICES / f"{name}.csv"
        old = {}
        if path.exists():
            with open(path, newline="") as f:
                old = {r["date"]: (r["date"], r["close"], r["adj_close"]) for r in csv.DictReader(f)}
        last = max(old) if old else ""
        new = [r for r in fetch(meta["yahoo"], rng) if r[0] > last and r[0] < today]  # skip today's unfinished bar
        rows = sorted(list(old.values()) + new)
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "close", "adj_close"])
            w.writerows(rows)
        print(f"{name}: +{len(new)} rows, last {rows[-1][0] if rows else 'none'}")

    sys.path.insert(0, str(ROOT / "scripts"))
    import build
    build.build()


if __name__ == "__main__":
    main()
