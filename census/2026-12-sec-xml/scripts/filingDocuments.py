#!/usr/bin/env python3
"""Stage 4b: which documents travel with each sampled filing, from its EDGAR filing-index page.

  filingDocuments.py SAMPLE.csv CACHE_DIR OUT_DIR

SAMPLE.csv is written by stage4Urls.py; CACHE_DIR is the folder fetchList.py saved into (holding
https/www.sec.gov/...). Each page's "Document Format Files" table lists the filing's documents. Rows
whose link goes into an xsl... folder are SEC renderings of an XML document, not documents filed, and
are dropped, as are the rows without a sequence number (the complete submission text file and the
submission archive).

Formats come from the file extension: xml, html (htm, html), pdf, text (txt), image (jpg, jpeg, gif,
png), paper (the placeholder EDGAR lists for a filing made on paper) and other. A "readable"
document is an html, pdf or text document: one a person reads and that could be tagged.

Writes documents.csv (one row per document), filings.csv (one row per filing) and
documents-summary.csv (one row per group and form type).
"""
import argparse, collections, csv, html, os, re, statistics

TABLE = re.compile(r'<table class="tableFile" summary="(?P<summary>[^"]*)">(?P<body>.*?)</table>', re.S)
TR = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
TD = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
HREF = re.compile(r'href="([^"]+)"')
TAG = re.compile(r"<[^>]+>")
FORMAT = {"xml": "xml", "htm": "html", "html": "html", "pdf": "pdf", "txt": "text",
          "jpg": "image", "jpeg": "image", "gif": "image", "png": "image", "paper": "paper"}
READABLE = ("html", "pdf", "text")


def cell(s):
    return html.unescape(TAG.sub("", s)).replace("\xa0", " ").strip()


def documents(page):
    for t in TABLE.finditer(page):
        if t["summary"] != "Document Format Files":
            continue
        for tr in TR.finditer(t["body"]):
            tds = TD.findall(tr.group(1))
            if len(tds) < 5:
                continue
            m = HREF.search(tds[2])
            if not m:
                continue
            href = m.group(1)
            seq, desc, dtype, size = cell(tds[0]), cell(tds[1]), cell(tds[3]), cell(tds[4])
            if "/xsl" in href or not seq:  # SEC rendering, or the complete submission text file / archive
                continue
            name = href.rsplit("/", 1)[-1]
            ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
            yield {"seq": seq, "description": desc, "file": name, "type": dtype,
                   "format": FORMAT.get(ext, "other"), "bytes": int(size) if size.isdigit() else 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("cache")
    ap.add_argument("outDir")
    a = ap.parse_args()
    os.makedirs(a.outDir, exist_ok=True)
    fDocs = open(os.path.join(a.outDir, "documents.csv"), "w", newline="")
    wDocs = csv.writer(fDocs)
    wDocs.writerow(["group", "form", "accession", "seq", "type", "format", "bytes", "file", "description"])
    filings, missing = [], 0
    for r in csv.DictReader(open(a.sample)):
        path = os.path.join(a.cache, r["url"].replace("https://", "https/", 1))
        if not os.path.exists(path):
            missing += 1
            continue
        docs = list(documents(open(path, encoding="utf-8", errors="replace").read()))
        for d in docs:
            wDocs.writerow([r["group"], r["form"], r["accession"], d["seq"], d["type"], d["format"],
                            d["bytes"], d["file"], d["description"]])
        readable = [d for d in docs if d["format"] in READABLE]
        primary = docs[0] if docs else {"format": "", "type": ""}
        filings.append({
            "group": r["group"], "form": r["form"], "accession": r["accession"], "documents": len(docs),
            "primary_format": primary["format"],
            "xml": sum(d["format"] == "xml" for d in docs),
            "html": sum(d["format"] == "html" for d in docs),
            "pdf": sum(d["format"] == "pdf" for d in docs),
            "text": sum(d["format"] == "text" for d in docs),
            "image": sum(d["format"] == "image" for d in docs),
            "readable_bytes": sum(d["bytes"] for d in readable),
            "readable_types": " | ".join(sorted({d["type"] for d in readable})),
        })
    fDocs.close()
    with open(os.path.join(a.outDir, "filings.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filings[0]))
        w.writeheader()
        w.writerows(filings)
    groups = collections.defaultdict(list)
    for x in filings:
        groups[(x["group"], x["form"])].append(x)
    with open(os.path.join(a.outDir, "documents-summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "form", "sampled", "with_readable", "with_html", "with_pdf", "pdf_only",
                    "with_text", "with_image", "primary_formats", "median_readable_kb", "top_readable_types"])
        for (g, form), xs in sorted(groups.items()):
            n = len(xs)
            share = lambda pred: f"{sum(1 for x in xs if pred(x)) / n:.2f}"
            prim = collections.Counter(x["primary_format"] for x in xs)
            types = collections.Counter(t for x in xs for t in x["readable_types"].split(" | ") if t)
            rb = [x["readable_bytes"] for x in xs if x["readable_bytes"]]
            w.writerow([g, form, n,
                        share(lambda x: x["html"] + x["pdf"] + x["text"] > 0),
                        share(lambda x: x["html"] > 0), share(lambda x: x["pdf"] > 0),
                        share(lambda x: x["pdf"] > 0 and x["html"] + x["text"] == 0),
                        share(lambda x: x["text"] > 0), share(lambda x: x["image"] > 0),
                        " ".join(f"{k or '-'}:{v}" for k, v in prim.most_common()),
                        round(statistics.median(rb) / 1024) if rb else 0,
                        " | ".join(f"{t} ({c})" for t, c in types.most_common(5))])
    print(f"filings {len(filings)}, missing pages {missing}")


if __name__ == "__main__":
    main()
