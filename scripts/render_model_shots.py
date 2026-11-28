"""Render Excel-style screenshots of selected workbook ranges (cached values, real styles).

Used once per company to create docs/assets/<id>/model-*.png. Needs openpyxl + Playwright.
Our own stance/rating cells are blanked so the public images carry no rating.
"""
import asyncio
import datetime as dt
import html
import re
import sys

import openpyxl
from openpyxl.utils import get_column_letter, column_index_from_string
from playwright.async_api import async_playwright

HIDE = {"NEUTRAL", "BUY", "SELL", "ADD", "REDUCE"}


def fmt(v, nf):
    if v is None:
        return ""
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%d-%b-%y")
    if isinstance(v, str):
        return "–" if v.strip().upper() in HIDE else v
    if isinstance(v, bool):
        return str(v)
    parts = nf.split(";")
    if v == 0 and len(parts) >= 3:
        return parts[2].strip('"') or "-"
    f = parts[0] if (v >= 0 or len(parts) < 2) else parts[1]
    neg = v < 0 and len(parts) >= 2
    x = abs(v) if neg else v
    m = re.search(r"0\.(0+)", f)
    d = len(m.group(1)) if m else 0
    if "%" in f:
        s = f"{x * 100:,.{d}f}%" if "," in f else f"{x * 100:.{d}f}%"
    elif f == "General":
        if float(v).is_integer():
            s = f"{v:,.0f}" if abs(v) >= 10000 else f"{v:.0f}"
        else:
            s = f"{v:,.2f}" if abs(v) >= 100 else (f"{v:.4f}".rstrip("0") if abs(v) < 1 else f"{v:.2f}")
        return s
    else:
        s = f"{x:,.{d}f}" if "#,##" in f else f"{x:.{d}f}"
        if "x" in f:
            s += "x"
    return f"({s})" if neg and "(" in f else s


def color(c, default=None):
    try:
        rgb = c.rgb
        if isinstance(rgb, str) and len(rgb) == 8 and rgb not in ("00000000",):
            return "#" + rgb[2:]
    except Exception:
        pass
    return default


def table_html(ws, rng, skip_rows=(), callouts=None):
    callouts = callouts or {}
    a, b = rng.split(":")
    c0, r0 = re.match(r"([A-Z]+)(\d+)", a).groups()
    c1, r1 = re.match(r"([A-Z]+)(\d+)", b).groups()
    c0, c1, r0, r1 = column_index_from_string(c0), column_index_from_string(c1), int(r0), int(r1)
    widths = []
    for ci in range(c0, c1 + 1):
        w = ws.column_dimensions[get_column_letter(ci)].width or 9
        widths.append(int(w * 7 + 6))
    out = [f'<table style="width:{34 + sum(widths)}px"><colgroup><col style="width:34px">' + "".join(f'<col style="width:{w}px">' for w in widths) + "</colgroup>"]
    out.append('<tr class="hd"><td></td>' + "".join(f"<td>{get_column_letter(ci)}</td>" for ci in range(c0, c1 + 1)) + "</tr>")
    for r in range(r0, r1 + 1):
        if r in skip_rows:
            continue
        cells = [f'<td class="rn">{r}</td>']
        for ci in range(c0, c1 + 1):
            cell = ws.cell(r, ci)
            v = cell.value
            text = fmt(v, cell.number_format)
            st = []
            bg = color(cell.fill.fgColor) if cell.fill and cell.fill.fill_type == "solid" else None
            if bg:
                st.append(f"background:{bg}")
            if cell.font:
                if cell.font.b:
                    st.append("font-weight:700")
                if cell.font.i:
                    st.append("font-style:italic")
                fc = color(cell.font.color) if cell.font.color else None
                if fc and fc != "#000000":
                    st.append(f"color:{fc}")
                if cell.font.sz and cell.font.sz > 12:
                    st.append(f"font-size:{cell.font.sz + 1}px")
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            al = cell.alignment.horizontal if cell.alignment else None
            st.append("text-align:" + (al if al in ("left", "center", "right") else ("right" if num else "left")))
            if isinstance(v, str) and not num:
                st.append("z-index:1")
            badge = ""
            key = f"{get_column_letter(ci)}{r}"
            if key in callouts:
                badge = f'<span class="bd">{callouts[key]}</span>'
            cells.append(f'<td class="{"cb" if badge else ""}" style="{";".join(st)}">{badge}{html.escape(text)}</td>')
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</table>")
    return "".join(out)


PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font:13px Carlito,Calibri,'Liberation Sans',sans-serif;color:#000}
.wb{display:inline-block;border:1px solid #c6c6c6}
.bar{width:0;min-width:100%;box-sizing:border-box;white-space:nowrap;background:#217346;color:#fff;font:600 12px 'Liberation Sans',sans-serif;padding:5px 10px}
.tabs{background:#f3f3f3;border-top:1px solid #c6c6c6;font:12px 'Liberation Sans',sans-serif;padding:0 8px;display:flex;gap:2px;width:0;min-width:100%;overflow:hidden;white-space:nowrap;box-sizing:border-box}
.tabs span{padding:4px 12px;color:#444}.tabs span.on{background:#fff;color:#217346;font-weight:700;border-bottom:2px solid #217346}
table{border-collapse:collapse;table-layout:fixed}
td{border:1px solid #e1e1e1;padding:2px 5px;height:20px;white-space:nowrap;overflow:visible;position:relative}td.cb{padding-left:22px}
tr.hd td,td.rn{background:#f3f3f3;color:#555;text-align:center;font:11px 'Liberation Sans',sans-serif;border-color:#d4d4d4}
.bd{position:absolute;left:3px;top:3px;background:#e3120b;color:#fff;font:700 11px 'Liberation Sans',sans-serif;border-radius:50%;width:16px;height:16px;line-height:16px;text-align:center;z-index:2}
</style></head><body><div class="wb"><div class="bar">{file}</div>{table}<div class="tabs">{tabs}</div></div></body></html>"""


async def render(jobs):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1800, "height": 900}, device_scale_factor=1.5)
        for j in jobs:
            await pg.set_content(j["html"])
            el = await pg.query_selector(".wb")
            await el.screenshot(path=j["out"])
            print("wrote", j["out"])
        await b.close()


def build_jobs(xlsx, fname, specs, outdir):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    jobs = []
    for i, s in enumerate(specs, 1):
        ws = wb[s["sheet"]]
        tabs = "".join(f'<span class="{"on" if n == s["sheet"] else ""}">{html.escape(n)}</span>' for n in wb.sheetnames)
        t = table_html(ws, s["range"], set(s.get("skip", [])), s.get("callouts"))
        jobs.append({"html": PAGE.replace("{file}", html.escape(fname)).replace("{table}", t).replace("{tabs}", tabs),
                     "out": f"{outdir}/model-{i}.png"})
    return jobs


if __name__ == "__main__":
    import json
    cfg = json.load(open(sys.argv[1]))
    jobs = []
    for c in cfg:
        jobs += build_jobs(c["xlsx"], c["name"], c["shots"], c["outdir"])
    asyncio.run(render(jobs))
