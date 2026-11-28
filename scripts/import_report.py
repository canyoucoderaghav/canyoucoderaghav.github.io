"""Turn a report (Claude doc XML export) into story blocks for the company page.

    python scripts/import_report.py hdfcbank

Reads   data/companies/<id>.report.xml   the report as exported from the Claude doc
        data/companies/<id>.story.json   where exhibits, interactive charts and model
                                         screenshots go (anchored to paragraph text)
Writes  data/companies/<id>.report.json  ordered blocks: h2, p, list, table, exhibit, chart, shots
"""
import html
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
CO = ROOT / "data" / "companies"


def inline(el):
    """Inline HTML for a paragraph: text runs with bold, italic and links."""
    out = []

    def walk(e, bold=False, ital=False, href=None):
        if e.tag in ("bold",):
            bold = True
        if e.tag in ("italic",):
            ital = True
        if e.tag == "link":
            href = e.get("href")
        if e.tag == "date":
            out.append(html.escape(e.get("value", "")))
        if e.tag == "mention":
            out.append(html.escape(e.get("name", "")))
        if e.text:
            t = html.escape(e.text)
            if href:
                t = f'<a href="{html.escape(href)}">{t}</a>'
            if ital:
                t = f"<i>{t}</i>"
            if bold:
                t = f"<b>{t}</b>"
            out.append(t)
        for ch in e:
            walk(ch, bold, ital, href)
            if ch.tail:
                out.append(html.escape(ch.tail))

    walk(el)
    s = "".join(out)
    return re.sub(r"</b><b>", "", s).strip()


def plain(s):
    return re.sub(r"<[^>]+>", "", html.unescape(s)).strip()


def parse(xml):
    root = ET.fromstring(xml)
    blocks, started = [], False
    for el in root:
        if el.tag == "paragraph":
            lvl = el.get("heading")
            h = inline(el)
            if lvl == "2":
                started = True
                blocks.append({"t": "h2", "text": plain(h), "id": re.sub(r"[^a-z0-9]+", "-", plain(h).lower()).strip("-")})
            elif not started:
                continue
            elif lvl:
                blocks.append({"t": "h3", "text": plain(h)})
            elif h:
                blocks.append({"t": "p", "html": h})
        elif not started:
            continue
        elif el.tag == "list":
            items = [inline(li.find("paragraph")) if li.find("paragraph") is not None else inline(li) for li in el.findall("listItem")]
            blocks.append({"t": "list", "kind": el.get("kind", "bullet"), "items": items})
        elif el.tag == "table":
            rows = []
            for r in el.findall("row"):
                rows.append([" ".join(inline(p) for p in c.findall("paragraph")) for c in r.findall("cell")])
            blocks.append({"t": "table", "rows": rows})
    return blocks


def apply(blocks, story):
    def find(prefix, kind=None):
        for i, b in enumerate(blocks):
            if kind and b["t"] != kind:
                continue
            txt = plain(b.get("html", "")) if b["t"] == "p" else (plain(b["rows"][0][0]) if b["t"] == "table" else b.get("text", ""))
            if txt.startswith(prefix):
                return i
        raise SystemExit(f"anchor not found: {prefix!r}")

    for ins in story.get("replace", []):
        i = find(ins["at"], ins.get("kind", "table"))
        blocks[i] = ins["block"]
    for ins in reversed(story.get("after", [])):
        i = find(ins["at"])
        if ins.get("skip_list"):
            while i + 1 < len(blocks) and blocks[i + 1]["t"] == "list":
                i += 1
        if ins.get("skip_table"):
            while i + 1 < len(blocks) and blocks[i + 1]["t"] == "table":
                i += 1
        for b in reversed(ins["blocks"]):
            blocks.insert(i + 1, b)
    for sec, add in story.get("end_of", {}).items():
        idx = [i for i, b in enumerate(blocks) if b["t"] == "h2"]
        s = next(i for i in idx if blocks[i]["text"] == sec)
        nxt = next((i for i in idx if i > s), len(blocks))
        blocks[nxt:nxt] = add
    return blocks


if __name__ == "__main__":
    cid = sys.argv[1]
    blocks = parse((CO / f"{cid}.report.xml").read_text())
    story = json.loads((CO / f"{cid}.story.json").read_text())
    blocks = apply(blocks, story)
    (CO / f"{cid}.report.json").write_text(json.dumps(blocks, ensure_ascii=False, indent=1))
    n = {}
    for b in blocks:
        n[b["t"]] = n.get(b["t"], 0) + 1
    print(cid, n)
