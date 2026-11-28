# Raghav Mundra: equity research portfolio

Live at **https://canyoucoderaghav.github.io**

A static portfolio built around independent, educational initiation-of-coverage reports on Indian listed companies: a home page (profile, credentials, contact), a research hub, one long-form page per company (snapshot, thesis, financials, Street vs my view, annotated model screenshots, assumptions, valuation, risks, report previews and downloads), a call tracker that measures every broker call and my own against the sector index, and an experience page.

No backend, no paid APIs, no database. GitHub Pages serves `docs/index.html`; a free GitHub Actions job updates prices on the 1st of each month.

## Layout

```
data/
  companies/hdfcbank.json   one file per covered company (all report figures live here)
  companies/vbl.json
  companies/_template.json  blank company file for the next report
  benchmarks.json           every price series: display name + Yahoo symbol
  prices/*.csv              daily closes (date, close, adj_close)
  site.json                 site title and URL
  profile.json              home and experience content (summary, roles, projects, credentials, links)
site/template.html          page design and all charts (one file)
scripts/build.py            data + template -> docs/index.html, computes tracker returns
scripts/update_prices.py    appends new closes, then rebuilds
scripts/render_model_shots.py  Excel-style screenshots of chosen workbook ranges
docs/                       the published site (GitHub Pages serves this folder)
docs/files/                 report PDFs, Excel models, resume
docs/assets/                portrait, link-preview image, model screenshots and report page previews
.github/workflows/monthly-prices.yml
```

## Hosting

GitHub Pages serves `docs/` from the `main` branch of `canyoucoderaghav.github.io`. Settings → Actions → General → Workflow permissions must be *Read and write* so the monthly job can commit.

## Routine upkeep

- **Monthly prices:** automatic. To run it now: Actions → *Monthly price update* → *Run workflow*.
- **If Yahoo blocks the job:** ask Claude to fetch the latest closes and update the CSVs (it can use Firecrawl), or run `python scripts/update_prices.py` on your own laptop and commit the result.
- **Local rebuild:** `python scripts/build.py` (standard library only, Python 3.9+).

## What the tracker measures

Price returns excluding dividends. The price at a call is the last close on or before the call date; a horizon return uses the last close on or before the date 1, 3, 6 or 12 months later. Benchmarks: each stock's sector index (Nifty Bank for HDFC Bank, Nifty FMCG for Varun Beverages). Horizons not yet reached show as pending.

## Disclaimer

Educational project by a student, not investment advice. The author is not a SEBI-registered research analyst. Broker figures are cited from their reports or press coverage; broker reports are linked, never reproduced or committed.
