#!/usr/bin/env python3
"""Stage 5: test whether the numbers in documents filed beside structured data can be found in that data.

  valueOverlap.py STAGE5_SAMPLE STAGE4_DIR CACHE OUT_DIR [--index-cache DIR] [--pdftotext pdftotext]
                  [--fonts DIR ...]

STAGE5_SAMPLE is stage5Urls.py's sample.csv; STAGE4_DIR holds stage 4's sample.csv (for the 497K filing-index
pages, which list the series and classes a 497K covers) and documents.csv (for the chart images). CACHE is the folder fetchList.py wrote, holding
the stage 5 documents and zips at <scheme>/<host>/<path>; --index-cache holds the stage 4 index pages
if they are elsewhere.

Numbers are compared as text. Each document's numbers are read into tokens: digits with thousands
separators removed and trailing decimal zeros dropped, so "1,234", "0.450" and "0.45%" become 1234,
0.45 and 0.45. Only tokens with at least 3 significant digits count; a value with none is not tested.
  nport  each N-PORT holding (invstOrSec) gives its value in dollars and in thousands and its balance,
         rounded to whole numbers. In a schedule laid out as an HTML table the holding is found when
         one table row holds its value and also its balance or the first word of its name. In a
         schedule with no table rows it is found when its value in dollars appears anywhere.
  ars    each numeric fact of the paired 10-K's Inline XBRL gives the number as the 10-K displays it;
         the fact is found when that number appears in the annual report
  497k   the same for the 485BPOS facts (rr or oef) whose context names one of the 497K's classes or
         series. The pair is the latest candidate 485BPOS (stage5Urls.py --candidates) that has any.
         A 497K headed as a supplement ("Supplement dated ...", "Supplement to ...") is reported apart.
To measure chance matches, every test is run a second time with each document set against the next
filing's data in the same test (the control).
PDFs are read with poppler's pdftotext. A document with under 2,000 characters of text is not scored (a
scanned PDF or a short notice). Nor is one whose text is over 2% control characters: its fonts have no
Unicode map, so the text does not decode. With --fonts, such a PDF is first given rebuilt Unicode maps
by glyphRemap.py, matching its glyph outlines against the installed fonts in those folders, and is
scored if its text then decodes; per-filing.csv then also gives the status and facts found before the
repair and the glyphs matched.

Writes per-filing.csv (one row per filing, with the control), summary.csv (one row per test and
measure) and 497k-by-kind.csv (fee table, expense example, returns ...).
"""
import argparse, csv, os, re, statistics, subprocess, sys, tempfile, zipfile
from collections import Counter, defaultdict

from lxml import etree, html

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # for glyphRemap.py

NUMBER = re.compile(r"(?<![\d.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
IX = "http://www.xbrl.org/2013/inlineXBRL"
XBRLI = "http://www.xbrl.org/2003/instance"
PARSER = etree.XMLParser(huge_tree=True, recover=True, resolve_entities=False, no_network=True)
NAME_SKIP = {"the", "inc", "corp", "co.", "ltd", "fund", "class", "trust"}


def norm(token):
    t = token.replace(",", "")
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t.lstrip("0") or "0"


def tokens(text):
    return {norm(m.group()) for m in NUMBER.finditer(text)}


def significant(token):
    return len(token.replace(".", "").lstrip("0"))


def wholeToken(x, divisor=1):
    """A number rounded to a whole token, or None if it is not a number or too short to test."""
    try:
        t = norm(str(round(abs(float(x)) / divisor)))
    except ValueError:
        return None
    return t if significant(t) >= 3 else None


def cachePath(cache, url):
    return os.path.join(cache, url.replace("://", "/", 1))


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


# ---- documents ---------------------------------------------------------------------------------

def readHtml(path):
    """(text, [(row tokens, row text lower-cased)] for each <tr>)."""
    with open(path, "rb") as f:
        root = html.fromstring(f.read())
    rows = []
    for tr in root.iter("tr"):
        t = tr.text_content().replace("\xa0", " ")
        rows.append((tokens(t), t.lower()))
    return root.text_content().replace("\xa0", " "), rows


def readPdf(path, pdftotext):
    out = subprocess.run([pdftotext, "-q", path, "-"], capture_output=True, timeout=600)
    return out.stdout.decode("utf-8", "replace")


def readDocuments(paths, pdftotext, references=None):
    """(text, table rows, repair): repair is None, or the text before glyphRemap.py rebuilt the
    Unicode maps of a PDF that has none, with the glyphs matched."""
    texts, rows, repair = [], [], None
    for p in paths:
        if p.lower().endswith(".pdf"):
            text = readPdf(p, pdftotext)
            if references and textStatus(text) == "text without Unicode map":
                from glyphRemap import repair as rebuildMaps
                with tempfile.TemporaryDirectory() as tmp:
                    fixed = os.path.join(tmp, "repaired.pdf")
                    fonts = rebuildMaps(p, fixed, references)
                    repair = {"before": text, "fonts": fonts}
                    text = readPdf(fixed, pdftotext)
            texts.append(text)
        else:
            t, r = readHtml(p)
            texts.append(t)
            rows += r
    return "\n".join(texts), rows, repair


def textStatus(text):
    body = text.strip()
    if len(body) < 2000:
        return "under 2,000 characters of text"
    control = sum(1 for ch in body if ord(ch) < 32 and ch not in "\n\r\t\f")
    return "text without Unicode map" if control > 0.02 * len(body) else "text"


# ---- data --------------------------------------------------------------------------------------

def nameKey(name):
    words = [w for w in re.findall(r"[a-z][a-z&'.-]+", name.lower()) if len(w) >= 3 and w not in NAME_SKIP]
    return words[0] if words else None


def nportHoldings(path):
    """[{usd, vals, bal, name, value}] for each invstOrSec of an N-PORT XML."""
    holdings = []
    for _, el in etree.iterparse(path, tag="{*}invstOrSec", huge_tree=True, recover=True):
        f = {local(c.tag): (c.text or "").strip() for c in el}
        usd = wholeToken(f.get("valUSD", ""))
        vals = {t for t in (usd, wholeToken(f.get("valUSD", ""), 1000)) if t}
        try:
            value = abs(float(f.get("valUSD", "")))
        except ValueError:
            value = 0.0
        holdings.append({"usd": usd, "vals": vals, "bal": wholeToken(f.get("balance", "")),
                         "name": nameKey(f.get("name", "")), "value": value})
        el.clear()
    return holdings


def inlineFacts(zipPath):
    """{(concept, contextRef): (displayed token or None, context text)} from a zip's Inline XBRL."""
    facts = {}
    with zipfile.ZipFile(zipPath) as z:
        for name in z.namelist():
            if not name.lower().endswith((".htm", ".html", ".xhtml")):
                continue
            data = z.read(name)
            if b"nonFraction" not in data:
                continue
            root = etree.fromstring(data, PARSER)
            if root is None:
                continue
            contexts = {c.get("id"): " ".join(t.strip() for t in c.itertext())
                        for c in root.iter(f"{{{XBRLI}}}context")}
            for f in root.iter(f"{{{IX}}}nonFraction"):
                found = [norm(m.group()) for m in NUMBER.finditer("".join(f.itertext()))]
                facts[(f.get("name"), f.get("contextRef"))] = (found[0] if found else None,
                                                               contexts.get(f.get("contextRef"), ""))
    return facts


def kind497(concept):
    n = concept.split(":")[-1]
    for part, label in (("ExpenseExample", "expense example"), ("AvgAnnlRtr", "average annual returns"),
                        ("AverageAnnualReturn", "average annual returns"), ("AnnlRtr", "annual returns"),
                        ("AnnualReturn", "annual returns"), ("BarChart", "annual returns"),
                        ("OverAssets", "fee table"), ("Fee", "fee table"), ("SalesCharge", "fee table"),
                        ("Turnover", "portfolio turnover")):
        if part in n:
            return label
    return "other"


# ---- matching ----------------------------------------------------------------------------------

def nportFound(holding, docTokens, rows, rowIndex):
    if not rows:
        return bool(holding["usd"]) and holding["usd"] in docTokens
    for val in holding["vals"]:
        for j in rowIndex.get(val, ()):
            rowTokens, rowText = rows[j]
            if holding["bal"] and holding["bal"] in rowTokens and holding["bal"] not in holding["vals"]:
                return True
            if holding["name"] and holding["name"] in rowText:
                return True
    return False


def score(test, data, doc):
    """(tested, found, value tested, value found) for one document against one filing's data."""
    text, docTokens, rows, rowIndex = doc
    tested = found = 0
    wt = wf = 0.0
    if test == "nport":
        for h in data:
            if not h["vals"]:
                continue
            hit = nportFound(h, docTokens, rows, rowIndex)
            tested, found, wt, wf = tested + 1, found + hit, wt + h["value"], wf + h["value"] * hit
    else:
        for tok, _ in data.values():
            if tok and significant(tok) >= 3:
                tested, found = tested + 1, found + (tok in docTokens)
    return tested, found, wt, wf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("stage4")
    ap.add_argument("cache")
    ap.add_argument("outDir")
    ap.add_argument("--index-cache", help="folder holding the stage 4 index pages, if not CACHE")
    ap.add_argument("--pdftotext", default="pdftotext")
    ap.add_argument("--fonts", nargs="+", help="repair PDFs with no Unicode map against the fonts in these folders")
    a = ap.parse_args()
    references = None
    if a.fonts:  # glyphRemap.py needs fontTools and pypdf, so it is imported only when asked for
        from glyphRemap import References
        references = References(a.fonts)
    os.makedirs(a.outDir, exist_ok=True)

    indexUrl = {r["accession"]: r["url"] for r in csv.DictReader(open(os.path.join(a.stage4, "sample.csv")))}
    images = Counter(d["accession"] for d in csv.DictReader(open(os.path.join(a.stage4, "documents.csv")))
                     if d["format"] == "image")
    byTest = defaultdict(list)
    for r in csv.DictReader(open(a.sample)):
        byTest[r["test"]].append(r)

    out, kinds = [], Counter()
    for test, group in byTest.items():
        docs, data, info, repairs = [], [], [], []
        for r in group:
            folder = indexUrl[r["accession"]].rsplit("/", 1)[0]
            paths = [cachePath(a.cache, f"{folder}/{f}") for f in r["files"].split()]
            extra = {}
            if test == "nport":
                data.append(nportHoldings(next(p for p in paths if p.endswith(".xml"))))
                paths = [p for p in paths if not p.endswith(".xml")]
            elif test == "ars":
                pair = cachePath(a.cache, r["pair_url"])
                data.append(inlineFacts(pair) if os.path.exists(pair) else None)
            else:
                page = open(cachePath(a.index_cache or a.cache, indexUrl[r["accession"]]), encoding="latin-1").read()
                ids = set(re.findall(r"\b[CS]\d{9}\b", page))
                chosen, extra = None, {"pair_used": "", "pair_rank": "", "candidates": 0}
                for rank, pa in enumerate(r["pair_candidates"].split(), 1):
                    z = cachePath(a.cache, f"https://www.sec.gov/Archives/edgar/data/{r['cik']}/"
                                           f"{pa.replace('-', '')}/{pa}-xbrl.zip")
                    if not os.path.exists(z):
                        continue
                    extra["candidates"] += 1
                    mine = {k: v for k, v in inlineFacts(z).items() if any(i in v[1] for i in ids)}
                    if mine:
                        chosen, extra["pair_used"], extra["pair_rank"] = mine, pa, rank
                        break
                data.append(chosen)
            text, rows, repair = readDocuments(paths, a.pdftotext, references)
            repairs.append(repair)
            rowIndex = defaultdict(list)
            for j, (rt, _) in enumerate(rows):
                for t in rt:
                    rowIndex[t].append(j)
            docs.append((text, tokens(text), rows, rowIndex))
            info.append(extra)

        n = len(group)
        for i, r in enumerate(group):
            text = docs[i][0]
            row = {"test": test, "accession": r["accession"], "doc_chars": len(text), "text_status": textStatus(text)}
            if test == "nport":
                row["method"] = "table row" if docs[i][2] else "value in dollars"
            if test == "497k":
                row["document"] = "supplement" if re.search(r"\bsupplement (?:dated|to)\b|\brange supplement\b", text[:2000], re.I) else "summary prospectus"
                row["chart_image"] = int(images[r["accession"]] > 0)
            if test == "ars":
                row["pair_accession"] = r["pair_accession"]
                head = text[:20000].upper()
                row["contains_10k"] = int("FORM 10-K" in head and "SECURITIES AND EXCHANGE COMMISSION" in head)
            row.update(info[i])
            if repairs[i]:
                before = repairs[i]["before"]
                fonts = [f for f in repairs[i]["fonts"] if f["drawn"]]
                row["text_status_before_repair"] = textStatus(before)
                row["fonts_repaired"] = sum(f["matched"] > 0 for f in fonts)
                row["glyphs_drawn"] = sum(f["drawn"] for f in fonts)
                row["glyphs_matched"] = sum(f["matched"] for f in fonts)
                if data[i] is not None:
                    row["found_before_repair"] = score(test, data[i], (before, tokens(before), [], {}))[1]
            for prefix, d in (("", data[i]), ("control_", data[(i + 1) % n])):
                if d is None:
                    continue
                t, f, wt, wf = score(test, d, docs[i])
                row[prefix + "tested"], row[prefix + "found"] = t, f
                if test == "nport":
                    row[prefix + "value_usd"], row[prefix + "value_found_usd"] = round(wt), round(wf)
            if test == "497k" and data[i] and row["document"] == "summary prospectus" and row["text_status"] == "text":
                for (concept, _), (tok, _) in data[i].items():
                    if tok and significant(tok) >= 3:
                        k = kind497(concept)
                        if k == "annual returns":
                            k += " (chart image in the filing)" if row["chart_image"] else " (no chart image)"
                        kinds[(k, "tested")] += 1
                        kinds[(k, "found")] += int(tok in docs[i][1])
            out.append(row)

    fields = list(dict.fromkeys(k for r in out for k in r))
    with open(os.path.join(a.outDir, "per-filing.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)

    summary = []
    for test in byTest:
        rs = [r for r in out if r["test"] == test]
        scored = [r for r in rs if r.get("tested") and r["text_status"] == "text"]

        def add(measure, value):
            summary.append({"test": test, "measure": measure, "value": value})

        def pooled(prefix, sub):
            t = sum(r.get(prefix + "tested", 0) for r in sub)
            return round(100 * sum(r.get(prefix + "found", 0) for r in sub) / t, 1) if t else ""

        def block(label, sub):
            shares = [100 * r["found"] / r["tested"] for r in sub]
            add(f"filings scored{label}", len(sub))
            add(f"values tested{label}", sum(r["tested"] for r in sub))
            add(f"values found %{label}", pooled("", sub))
            add(f"values found % in the control{label}", pooled("control_", sub))
            add(f"median filing found %{label}", round(statistics.median(shares), 1) if shares else "")
            add(f"filings with 90%+ found{label}", sum(s >= 90 for s in shares))
            add(f"filings with under 10% found{label}", sum(s < 10 for s in shares))

        add("filings in the sample", len(rs))
        for status, k in Counter(r["text_status"] for r in rs).items():
            if status != "text":
                add(f"documents with {status}", k)
        block("", scored)
        if test == "nport":
            vt = sum(r["value_usd"] for r in scored)
            add("portfolio value found %", round(100 * sum(r["value_found_usd"] for r in scored) / vt, 1))
            for method in ("table row", "value in dollars"):
                block(f" (matched by {method})", [r for r in scored if r["method"] == method])
        if test == "ars":
            add("pairs missing (no XBRL zip)", sum("tested" not in r for r in rs))
            block(" (10-K inside the report)", [r for r in scored if r["contains_10k"]])
            block(" (no 10-K inside the report)", [r for r in scored if not r["contains_10k"]])
        if test == "497k":
            add("supplements among the 497Ks", sum(r["document"] == "supplement" for r in rs))
            block(" (summary prospectuses)", [r for r in scored if r["document"] == "summary prospectus"])
            block(" (supplements)", [r for r in scored if r["document"] == "supplement"])
            add("497Ks with no candidate 485BPOS naming their classes", sum(not r["pair_used"] for r in rs))
            add("497Ks paired with the latest candidate", sum(r["pair_rank"] == 1 for r in rs))
    with open(os.path.join(a.outDir, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["test", "measure", "value"])
        w.writeheader()
        w.writerows(summary)
    with open(os.path.join(a.outDir, "497k-by-kind.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "tested", "found", "found %"])
        for k in sorted({k for k, _ in kinds}, key=lambda k: -kinds[(k, "tested")]):
            t, fnd = kinds[(k, "tested")], kinds[(k, "found")]
            w.writerow([k, t, fnd, round(100 * fnd / t, 1) if t else ""])


if __name__ == "__main__":
    main()
