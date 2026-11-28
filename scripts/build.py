"""Build the static research dashboard.

Reads   data/companies/*.json   one file per covered company (see companies/_template.json)
        data/benchmarks.json    display names for price series
        data/prices/*.csv       daily closes (date, close, adj_close)
Writes  index.html              the whole site in one file (GitHub Pages serves the repo root)

Run:    python scripts/build.py
"""
import csv
import datetime as dt
import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT  # GitHub Pages serves the repo root of <user>.github.io
TEMPLATE = ROOT / "site" / "template.html"
HORIZONS = [1, 3, 6, 12]  # months


def load_prices(name):
    path = DATA / "prices" / f"{name}.csv"
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append((dt.date.fromisoformat(r["date"]), float(r["close"])))
    rows.sort()
    return rows


def close_on_or_before(series, day):
    """Last close on or before `day` (a call dated on a weekend uses the prior close)."""
    best = None
    for d, c in series:
        if d <= day:
            best = (d, c)
        else:
            break
    return best


def add_months(day, months):
    m = day.month - 1 + months
    y = day.year + m // 12
    m = m % 12 + 1
    last = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return dt.date(y, m, min(day.day, last))


def ret(a, b):
    return round((b / a - 1) * 100, 2)


def track_call(series, bench, call_date, target):
    """Price returns of the stock and its sector benchmark after a call."""
    last_day = series[-1][0]
    pub = close_on_or_before(series, call_date)
    bpub = close_on_or_before(bench, call_date)
    if pub is None or bpub is None:
        return None
    out = {
        "pub_date": pub[0].isoformat(),
        "pub_price": round(pub[1], 2),
        "implied": ret(pub[1], target) if target else None,
        "h": {},
    }
    for m in HORIZONS:
        end = add_months(call_date, m)
        if end > last_day:
            out["h"][str(m)] = None  # pending
            continue
        p = close_on_or_before(series, end)[1]
        b = close_on_or_before(bench, end)[1]
        out["h"][str(m)] = {"stock": ret(pub[1], p), "bench": ret(bpub[1], b)}
    out["to_date"] = {
        "stock": ret(pub[1], series[-1][1]),
        "bench": ret(bpub[1], bench[-1][1]),
        "days": (last_day - pub[0]).days,
    }
    if target:
        out["target_hit"] = any(c >= target for d, c in series if d > pub[0]) if target > pub[1] \
            else any(c <= target for d, c in series if d > pub[0])
    return out


def weekly(series):
    """Last close of each ISO week, for charts."""
    out = {}
    for d, c in series:
        out[d.isocalendar()[:2]] = (d, c)
    return [[d.isoformat(), round(c, 2)] for d, c in sorted(out.values())]


def build():
    names = json.loads((DATA / "benchmarks.json").read_text())
    companies = []
    for path in sorted((DATA / "companies").glob("*.json")):
        if path.name.startswith("_") or path.name.count(".") > 1:
            continue
        companies.append(json.loads(path.read_text()))
    companies.sort(key=lambda c: c.get("order", 99))

    needed = set()
    for c in companies:
        needed.add(c["price_file"])
        needed.update(c["benchmarks"])
    prices = {n: load_prices(n) for n in sorted(needed)}
    as_of = min(prices[n][-1][0] for n in needed)

    tracker = []
    for c in companies:
        s = prices[c["price_file"]]
        b = prices[c["benchmarks"][0]]  # sector benchmark
        price = s[-1][1]
        ini = c["initiation"]

        tps = [x["tp"] for x in c["brokers"]]
        c["consensus"] = {
            "count": len(tps), "mean": round(statistics.mean(tps)),
            "median": statistics.median(tps), "high": max(tps), "low": min(tps),
        }
        c["live"] = {
            "price": round(price, 2), "date": s[-1][0].isoformat(),
            "implied": ret(price, ini["fair_value"]),
            "since_initiation": ret(ini["ref_price"], price),
            "gap_to_street": ret(ini["fair_value"], c["consensus"]["median"]),
        }

        # file links: only show files that exist in the site
        files = {}
        for k, v in c.get("files", {}).items():
            if v and (v.startswith("http") or (DOCS / v).exists()):
                files[k] = v
        c["files_live"] = files
        c["model_shots"] = [m for m in c.get("model_shots", []) if (DOCS / m["src"]).exists()]
        c["report_previews"] = [m for m in c.get("report_previews", []) if (DOCS / m["src"]).exists()]
        rp = DATA / "companies" / f"{c['id']}.report.json"
        c["story"] = json.loads(rp.read_text()) if rp.exists() else []

        ours = track_call(s, b, dt.date.fromisoformat(ini["date"]), ini["fair_value"])
        ours["pub_price"] = ini["ref_price"]
        ours["implied"] = ret(ini["ref_price"], ini["fair_value"])
        tracker.append({"company": c["id"], "source": "ours", "broker": "Our initiation",
                        "date": ini["date"], "rating": "–", "tp": ini["fair_value"], **ours})
        for x in c["brokers"]:
            t = track_call(s, b, dt.date.fromisoformat(x["date"]), x["tp"])
            if t:
                x.update({"pub_price": t["pub_price"], "implied": t["implied"],
                          "since": t["to_date"]["stock"]})
                tracker.append({"company": c["id"], "source": "broker", "broker": x["broker"],
                                "date": x["date"], "rating": x["rating"], "tp": x["tp"], **t})

    charts = {n: weekly(p) for n, p in prices.items()}
    site = {
        "site": json.loads((DATA / "site.json").read_text()),
        "profile": json.loads((DATA / "profile.json").read_text()),
        "as_of": as_of.isoformat(),
        "built": dt.date.today().isoformat(),
        "names": {k: v["name"] for k, v in names.items()},
        "companies": companies,
        "tracker": tracker,
        "prices": charts,
        "horizons": HORIZONS,
    }
    blob = json.dumps(site, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", blob)
    html = html.replace("/*__OGIMAGE__*/", site["site"].get("site_url", "") + "assets/og.png")
    (DOCS / "index.html").write_text(html)
    (DOCS / ".nojekyll").write_text("")
    print(f"Built index.html: {len(companies)} companies, {len(tracker)} tracked calls, prices to {as_of}")


if __name__ == "__main__":
    build()
