# Handoff: equity research portfolio

State as of 29-Nov-2026.

## Done
- **HDFC Bank** initiation (28-Nov-26): fair value ₹880 (Dec-27), price ₹857.25, bull ₹1,084 / bear ₹602, weighted ₹865. Three-stage residual income + subsidiaries; CoE 12.33%. 12 broker calls, median ₹945.
- **Varun Beverages** initiation (28-Nov-26): fair value ₹420 (Dec-27), price ₹424.90, bull ₹494 / bear ₹277, weighted ₹406. 50/50 DCF (WACC 12.55%) and 35x CY28E P/E. 12 broker calls, median ₹535.
- Reports exist as Claude docs (private to Raghav) and as designed PDFs + Excel models (downloaded from the original chat).
- **Portfolio site** live at https://canyoucoderaghav.github.io (repo canyoucoderaghav/canyoucoderaghav.github.io, served from the repo root): home with profile and photo, research hub, one tab per company carrying the full report as a story (all sections and tables, PDF exhibits, interactive charts, annotated model screenshots, page previews, downloads), call tracker (with an explainer), experience. All figures come from `data/companies/*.json` (mirroring the reports) and `data/profile.json` (mirroring the ER resume of 28-Nov-26).

## Changes on 29-Nov-2026
- Home hero: the small round avatar became a framed 4:5 portrait (`assets/raghav_portrait.jpg`, lightly sharpened) on the right; the duplicate "Initiations of coverage" box was removed from the hero (coverage cards sit one section below).
- New "Off the clock" interests section on Home (`interests` in `data/profile.json`). Raghav is vegetarian.
- Project bullets in `profile.json` and `files/Raghav_Mundra_Resume.pdf` now match the 29-Nov ER resume (which links GitHub canyoucoderaghav and this site).

## Standing decisions
- Educational framing on the site pages: fair value, range and the 15%-upside level, no rating badge. The downloadable PDFs and models are published unchanged (they include the 'Neutral, educational stance' box), by Raghav's choice.
- Contact on the public site: email, phone, LinkedIn (raghavbitsp), GitHub (canyoucoderaghav).
- 12-month horizon. Internal scale: Buy >15%, Add 5–15%, Neutral −5% to +5%, Sell <−5%.
- Cost of equity by CAPM, two methods averaged (Damodaran local-currency and practitioner 5.5% ERP).
- Benchmarks: sector index per stock (Nifty Bank, Nifty FMCG), Nifty 50 kept in the data.
- ₹0 budget: GitHub Pages + Actions, Yahoo chart endpoint, no paid APIs. Broker PDFs are never committed.
- Monthly price update only; financial updates are optional.
- Raghav chose to publish now; a Morgan Stanley compliance check was recommended.

## Open
- Next company: see `ADD_A_COMPANY.md`.
