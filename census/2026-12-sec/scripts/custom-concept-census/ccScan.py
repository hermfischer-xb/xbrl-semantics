#!/usr/bin/env python3
"""Custom-concept census over cached EDGAR filing zips (read-only, no network).

  ccScan.py FEED.tsv OUTDIR SHARD NSHARDS [LIMIT]

FEED.tsv is the census feed index (feedIndex.py: accession, month, form, cik, filingDate, ..., kind, docs, zip).
Rows are taken where (row number % NSHARDS) == SHARD; LIMIT keeps only the first LIMIT feed rows (for a pilot).
Appends to OUTDIR/rows-SHARD.csv and OUTDIR/done-SHARD.txt; accessions already in done-SHARD.txt are skipped.

One CSV row per (filing, part). part = "main", or "fee" for documents carrying ffd facts and no us-gaap facts
(EX-FILING FEES exhibits), so fee exhibits can be tabulated apart from the filing they ride in.

Custom namespace = targetNamespace of any .xsd in the zip; if the zip has no .xsd, fallback: namespace host not
under fasb.org, xbrl.sec.gov, xbrl.ifrs.org, xbrl.org (ns_fallback=1).
Facts: every ix:nonFraction / ix:fraction / ix:nonNumeric in every inline document (no dedup; ix:tuple itself is not
counted, its leaf items are); plain XML: every leaf item of the instance.
"""
import csv, io, os, re, sys, time, zipfile
from urllib.parse import urlparse
from lxml import etree

IX = "{http://www.xbrl.org/2013/inlineXBRL}"
XBRLI = "{http://www.xbrl.org/2003/instance}"
XBRLDI = "{http://xbrl.org/2006/xbrldi}"
NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"
FACT_TAGS = {IX + "nonFraction": 1, IX + "fraction": 1, IX + "nonNumeric": 0}
NONITEM_NS = {"http://www.xbrl.org/2003/instance", "http://www.xbrl.org/2003/linkbase",
              "http://www.w3.org/1999/xlink"}
STD_HOSTS = ("fasb.org", "xbrl.sec.gov", "xbrl.ifrs.org", "xbrl.org")
USGAAP_RE = re.compile(r"^http://fasb\.org/us-gaap/(\d{4})")
SRT_RE = re.compile(r"^http://fasb\.org/srt/\d{4}")
FFD_RE = re.compile(r"^http://xbrl\.sec\.gov/ffd/")
DEI_RE = re.compile(r"^http://xbrl\.sec\.gov/dei/")
HERE = os.path.dirname(os.path.abspath(__file__))
# The unpacked us-gaap-2026 package (https://xbrl.fasb.org/us-gaap/2026/us-gaap-2026.zip).
FASB = os.path.expanduser(os.environ.get("US_GAAP_2026_DIR", os.path.join(os.environ.get("XBRL_CACHE", "~/xbrl-cache"), "https/xbrl.fasb.org/us-gaap/2026")))

COLS = ["accession", "cik", "form", "filingDate", "month", "kind", "part", "docs", "dei_doctype", "usgaap_year",
        "ns_fallback", "facts", "numeric", "nil", "custom_facts", "custom_numeric", "concepts", "custom_concepts",
        "std_facts_custom_member", "facts_custom_axis", "usgaap_facts", "usgaap_numeric", "usgaap_num_trait",
        "usgaap_num_cs", "usgaap_num_cde", "usgaap_concepts", "usgaap_concepts_not2026", "usgaap_facts_not2026",
        "srt_numeric", "srt_num_trait", "srt_num_cs", "ffd_facts", "unresolved_ctx", "secs", "error"]


def loadNames():
    """2026 element local names, plus the three FASB 2026 meta name sets keyed by prefix (us-gaap, srt)."""
    elts = set()
    for _, el in etree.iterparse(f"{FASB}/elts/us-gaap-2026.xsd", tag="{http://www.w3.org/2001/XMLSchema}element"):
        if el.get("name"):
            elts.add(el.get("name"))
        el.clear()
    # FASB 2026 meta sets as prefix:name lines (fasb-meta-2026/, built by common/standard-sections/build.sh from the meta
    # xsd arcs: trait-concept targets, class-subclass sources+targets, concept-dimensional-equivalent sources)
    def load(fn):
        out = {"us-gaap": set(), "srt": set()}
        for line in open(f"{HERE}/fasb-meta-2026/{fn}"):
            if ":" in line:
                p, l = line.strip().split(":", 1)
                out.setdefault(p, set()).add(l)
        return out
    return elts, load("trait.txt"), load("classSubclass.txt"), load("dimEquiv.txt")


def qn(text, nsmap):
    if not text:
        return None, None
    text = text.strip()
    if ":" in text:
        p, l = text.split(":", 1)
        return nsmap.get(p), l
    return nsmap.get(None), text


def isStdHost(ns):
    host = urlparse(ns).netloc.lower() if ns else ""
    return any(host == h or host.endswith("." + h) for h in STD_HOSTS)


def parseContext(el):
    exp, typ = [], []
    for m in el.iter(XBRLDI + "explicitMember"):
        dns, _ = qn(m.get("dimension"), m.nsmap)
        mns, _ = qn(m.text, m.nsmap)
        exp.append((dns, mns))
    for m in el.iter(XBRLDI + "typedMember"):
        dns, _ = qn(m.get("dimension"), m.nsmap)
        typ.append(dns)
    return exp, typ


def scanInline(fh, facts, ctx, doctypes, d):
    # Elements are cleared as the parse goes, except inside a context or fact (whose children are still needed
    # when the context or fact itself ends); `inside` counts the open context/fact ancestors.
    inside = 0
    for ev, el in etree.iterparse(fh, events=("start", "end"), huge_tree=True, resolve_entities=False,
                                  no_network=True):
        t = el.tag
        keep = t in FACT_TAGS or t == XBRLI + "context"
        if ev == "start":
            inside += keep
            continue
        if t in FACT_TAGS:
            ns, local = qn(el.get("name"), el.nsmap)
            facts.append((ns, local, FACT_TAGS[t], el.get(NIL) in ("true", "1"), el.get("contextRef"), d))
            if local == "DocumentType" and ns and DEI_RE.match(ns):
                doctypes.add("".join(el.itertext()).strip())
        elif t == XBRLI + "context":
            ctx[d][el.get("id")] = parseContext(el)
        inside -= keep
        if inside == 0:
            el.clear()
            parent = el.getparent()
            if parent is not None:
                while el.getprevious() is not None:
                    del parent[0]


def scanXml(fh, facts, ctx, doctypes, d):
    root = etree.parse(fh, etree.XMLParser(huge_tree=True, resolve_entities=False, no_network=True)).getroot()
    for el in root:
        if not isinstance(el.tag, str):
            continue
        if el.tag == XBRLI + "context":
            ctx[d][el.get("id")] = parseContext(el)
    for el in root.iter():
        if not isinstance(el.tag, str) or el is root:
            continue
        ns = etree.QName(el).namespace
        if ns in NONITEM_NS or ns == XBRLDI[1:-1]:
            continue
        if el.get("contextRef") is None:  # tuple (or other non-item): its leaf items are visited by iter()
            continue
        local = etree.QName(el).localname
        facts.append((ns, local, 1 if el.get("unitRef") is not None else 0, el.get(NIL) in ("true", "1"),
                      el.get("contextRef"), d))
        if local == "DocumentType" and ns and DEI_RE.match(ns):
            doctypes.add((el.text or "").strip())


def scanFiling(row, names):
    elts, trait, cs, cde = names
    t0 = time.time()
    with zipfile.ZipFile(row["zip"]) as z:
        members = z.namelist()
        extNs = set()
        for m in members:
            if m.lower().endswith(".xsd"):
                with z.open(m) as fh:
                    for _, el in etree.iterparse(fh, events=("start",), no_network=True, resolve_entities=False):
                        if el.get("targetNamespace"):
                            extNs.add(el.get("targetNamespace"))
                        break
        docs = [x for x in row["docs"].split("|") if x]
        base = {os.path.basename(m): m for m in members}
        docs = [base.get(x, x) for x in docs]
        docs = [x for x in docs if x in members]
        if not docs:
            raise ValueError("no listed instance document in zip")
        facts, ctx, docTypesByDoc = [], [{} for _ in docs], [set() for _ in docs]
        for d, m in enumerate(docs):
            with z.open(m) as fh:
                (scanInline if row["kind"] == "inline" else scanXml)(fh, facts, ctx, docTypesByDoc[d], d)
    fallback = 0 if extNs else 1
    isCustom = (lambda ns: ns in extNs) if extNs else (lambda ns: not isStdHost(ns))
    # classify documents: fee = has ffd facts, no us-gaap facts
    ffdN = [0] * len(docs)
    ugN = [0] * len(docs)
    for ns, _, _, _, _, d in facts:
        if ns:
            if FFD_RE.match(ns):
                ffdN[d] += 1
            elif USGAAP_RE.match(ns):
                ugN[d] += 1
    part = ["fee" if ffdN[d] and not ugN[d] else "main" for d in range(len(docs))]
    out = []
    for p in ("main", "fee"):
        ds = [d for d in range(len(docs)) if part[d] == p]
        if not ds:
            continue
        pooled = {}
        for d in ds:
            for k, v in ctx[d].items():
                pooled.setdefault(k, v)
        c = dict.fromkeys(COLS[11:-2], 0)
        concepts, custConcepts, ugConcepts, years, dts = set(), set(), set(), set(), set()
        for d in ds:
            dts |= docTypesByDoc[d]
        for ns, local, num, nil, cref, d in facts:
            if part[d] != p:
                continue
            c["facts"] += 1
            c["numeric"] += num
            c["nil"] += nil
            cust = bool(ns) and isCustom(ns)
            concepts.add((ns, local))
            if cust:
                c["custom_facts"] += 1
                c["custom_numeric"] += num
                custConcepts.add((ns, local))
            cx = ctx[d].get(cref) or pooled.get(cref)
            if cx is None:
                c["unresolved_ctx"] += 1
            else:
                exp, typ = cx
                if not cust and any(mns and isCustom(mns) for _, mns in exp):
                    c["std_facts_custom_member"] += 1
                if any(dns and isCustom(dns) for dns, _ in exp) or any(dns and isCustom(dns) for dns in typ):
                    c["facts_custom_axis"] += 1
            if ns and FFD_RE.match(ns):
                c["ffd_facts"] += 1
            mm = USGAAP_RE.match(ns) if ns else None
            if mm:
                years.add(mm.group(1))
                c["usgaap_facts"] += 1
                ugConcepts.add(local)
                if local not in elts:
                    c["usgaap_facts_not2026"] += 1
                if num:
                    c["usgaap_numeric"] += 1
                    c["usgaap_num_trait"] += local in trait["us-gaap"]
                    c["usgaap_num_cs"] += local in cs["us-gaap"]
                    c["usgaap_num_cde"] += local in cde["us-gaap"]
            elif num and ns and SRT_RE.match(ns):
                c["srt_numeric"] += 1
                c["srt_num_trait"] += local in trait["srt"]
                c["srt_num_cs"] += local in cs["srt"]
        if c["facts"] == 0:
            continue
        c["concepts"] = len(concepts)
        c["custom_concepts"] = len(custConcepts)
        c["usgaap_concepts"] = len(ugConcepts)
        c["usgaap_concepts_not2026"] = sum(1 for l in ugConcepts if l not in elts)
        out.append({"accession": row["accession"], "cik": row["cik"], "form": row["form"],
                    "filingDate": row["filingDate"], "month": row["month"], "kind": row["kind"], "part": p,
                    "docs": len(ds), "dei_doctype": "|".join(sorted(dts)), "usgaap_year": "|".join(sorted(years)),
                    "ns_fallback": fallback, **c, "secs": round(time.time() - t0, 3), "error": ""})
    return out


def main():
    feed, outdir, shard, nshards = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
    os.makedirs(outdir, exist_ok=True)
    names = loadNames()
    donePath, rowsPath = f"{outdir}/done-{shard}.txt", f"{outdir}/rows-{shard}.csv"
    done = set(open(donePath).read().split()) if os.path.exists(donePath) else set()
    newFile = not os.path.exists(rowsPath)
    with open(feed, newline="", encoding="utf-8") as fh, open(rowsPath, "a", newline="", encoding="utf-8") as of, \
            open(donePath, "a") as df:
        w = csv.DictWriter(of, fieldnames=COLS)
        if newFile:
            w.writeheader()
        for i, row in enumerate(csv.DictReader(fh, delimiter="\t")):
            if limit is not None and i >= limit:
                break
            if i % nshards != shard or row["accession"] in done or not row["zip"] or row["kind"] == "none":
                continue
            t0 = time.time()
            try:
                rows = scanFiling(row, names)
            except Exception as e:
                rows = [{k: "" for k in COLS} | {"accession": row["accession"], "cik": row["cik"], "form": row["form"],
                         "filingDate": row["filingDate"], "month": row["month"], "kind": row["kind"],
                         "secs": round(time.time() - t0, 3), "error": f"{type(e).__name__}: {e}"[:300]}]
            w.writerows(rows)
            of.flush()
            df.write(row["accession"] + "\n")
            df.flush()


if __name__ == "__main__":
    main()
