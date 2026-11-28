# Adding a company

The dashboard rebuilds from data files, so a new company never needs design or code changes.

## What to ask Claude

Open a new chat in the ER project and paste:

> Initiate coverage on **[Company] ([NSE ticker])**, same process as HDFC Bank and VBL: research and broker calls, Excel model, report (doc + designed PDF), then add it to the dashboard. Sector benchmark: **[index, e.g. Nifty IT]**.

Claude then does the following. You can also do the dashboard part yourself.

1. Copy `data/companies/_template.json` to `data/companies/<id>.json` (id = lowercase ticker) and fill it from the finished report: fair value and scenarios, the summary and history tables, drivers, peers, valuation build, CAPM inputs, sensitivity grid, every dated broker call, the bridge, risks and catalysts. Use the report's numbers exactly; the page shows what the file says.
2. Add the stock and, if new, its sector index to `data/benchmarks.json`, for example `"INFY": {"name": "Infosys", "yahoo": "INFY.NS"}` and `"NIFTYIT": {"name": "Nifty IT", "yahoo": "^CNXIT"}`.
3. Load five years of prices: `python scripts/update_prices.py --range 5y`. (If the network is blocked, Claude fetches the same Yahoo chart URL through Firecrawl and writes `data/prices/<NAME>.csv`.)
4. Put the PDF and Excel model in `files/` under the names in the `files` field. Then make the visuals:
   - Report page previews: `pdftoppm -r 110 -jpeg files/<Report>.pdf assets/<id>/report` and list them in `report_previews` with a caption per page.
   - Model screenshots: add the sheet ranges and callout cells to a small JSON config and run `python scripts/render_model_shots.py <config>.json` (see the script header); list them in `model_shots` with a title and numbered notes.
   - Fill `workbook` with the sheet list and formula count.
   - Exhibits: `pdfimages -png` on the PDF, flatten each image onto white, save as `assets/<id>/exNN.png`.
   - The story: export the Claude doc as XML to `data/companies/<id>.report.xml`, write `data/companies/<id>.story.json` (which exhibit, chart or model screenshot goes after which paragraph; copy hdfcbank.story.json), then run `python scripts/import_report.py <id>`.
5. Build: `python scripts/build.py`. Check the new page, then commit.

The coverage page, navigation, tracker filters, library and headline figures pick up the new company automatically.

## Checks before publishing

- Price in the JSON's `initiation.ref_price` matches the report's price date.
- Broker mean and median on the page match the report's consensus table.
- Each broker call has a real date and source; drop calls you cannot date.
- No BUY/SELL badge for our own call (educational framing); fair value, range and the 15%-upside level only.
