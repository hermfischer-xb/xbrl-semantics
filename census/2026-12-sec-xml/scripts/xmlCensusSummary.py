#!/usr/bin/env python3
"""Join stage 1 (filings by form type) and stage 2 (schema inventory) into per-specification results.

  xmlCensusSummary.py BY_FORM_TYPE.csv INVENTORY_DIR OUT_DIR

Reads by-form-type.csv from formIndexCensus.py and elements.csv / submission-types.csv from
xmlSchemaInventory.py. Forms are assigned to a specification by the submission types its header schema
enumerates; specifications whose schemas do not enumerate them are assigned from CURATED below. The
EDGARLink Online specification is left out of the assignment: it describes the submission envelope used
by most HTML, text and XBRL submissions, not a form's own data.

Body data points exclude the submission header (headerData), attached-document lists, schema version and
footnote references. A table is a distinct repeating ancestor (an element or group with maxOccurs > 1).
Identifier kinds are found by whole words of camelCase element names (cik, cusip, isin, lei, figi, crd,
ticker or trading symbol, series or class id, file number).

Writes volume-by-spec.csv and specs-summary.csv to OUT_DIR, and prints the totals.
"""
import collections, csv, os, re, sys

CURATED = {  # specifications whose schemas carry no submission-type enumeration (types from the spec titles)
    "ownershipxmltechspec-v5-6": "3 3/A 4 4/A 5 5/A",
    "formdxmltechspec-81_d": "D D/A",
    "form-25-nse-xml-43": "25-NSE 25-NSE/A",
    "form-sh-er-xml-23": "SH-ER SH-ER/A",
    "absxml-31": "ABS-EE ABS-EE/A",
}
ENVELOPE = "edgarlink-online-xml-tech-spec-52"


def words(name):
    return [w.lower() for w in re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+", name)]


def idKinds(name):
    w = words(name)
    s, joined = set(w), "".join(w)
    kinds = []
    for k in ("cik", "cusip", "isin", "lei", "figi", "crd"):
        if k in s or joined == k:
            kinds.append(k.upper())
    if "ticker" in s or ("trading" in s and "symbol" in s):
        kinds.append("ticker")
    if ("series" in s or "class" in s) and "id" in s:
        kinds.append("series/class id")
    if "file" in s and ("number" in s or "no" in s):
        kinds.append("SEC file number")
    return kinds


def idName(r):
    """The name to test for an identifier: the leaf, or for an attribute or a `value` child (N-PORT writes
    <isin value="..."/>, ownership forms write <issuerCik>, value wrappers write <x><value>), the parent too."""
    parts = r["path"].split("/")
    if r["leaf"].startswith("@") or r["leaf"] == "value":
        return parts[-2] + " " + r["leaf"].lstrip("@") if len(parts) > 1 else r["leaf"]
    return r["leaf"]


def isBody(r):
    p = r["path"]
    return not ("/headerData/" in p + "/" or p.startswith("edgarSubmission/documents") or "footnoteId" in p
                or p.endswith("schemaVersion"))


def main():
    byForm, invDir, outDir = sys.argv[1:4]
    os.makedirs(outDir, exist_ok=True)
    counts = {r["form"]: r for r in csv.DictReader(open(byForm))}
    years = [c[len("filings_"):] for c in next(csv.reader(open(byForm))) if c.startswith("filings_")]

    forms = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(invDir, "submission-types.csv"))):
        if r["spec"] != ENVELOPE and r["submission_type"] not in forms[r["spec"]]:
            forms[r["spec"]].append(r["submission_type"])
    for spec, types in CURATED.items():
        for t in types.split():
            if t not in forms[spec]:
                forms[spec].append(t)

    leaves = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(invDir, "elements.csv"))):
        if isBody(r):
            leaves[r["spec"]].append(r)

    vol, summ = [], []
    for spec in sorted(set(forms) | set(leaves)):
        fs = forms.get(spec, [])
        n = {y: sum(int(counts[f][f"filings_{y}"]) for f in fs if f in counts) for y in years}
        total = sum(int(counts[f]["filings"]) for f in fs if f in counts)
        xbrl = sum(int(counts[f]["xbrl_filings"]) for f in fs if f in counts)
        ciks = max((int(counts[f]["distinct_ciks"]) for f in fs if f in counts), default=0)
        vol.append([spec, " ".join(fs), *[n[y] for y in years], total, xbrl, ciks,
                    " ".join(f for f in fs if f not in counts)])
        rs = leaves.get(spec, [])
        ids = collections.Counter(k for r in rs for k in idKinds(idName(r)))
        tables = {r["repeating_ancestor"] for r in rs if r["repeating_ancestor"]}
        numeric = sum(1 for r in rs if r["base"] in ("decimal", "integer", "int", "long", "double", "float",
                                                       "nonNegativeInteger", "positiveInteger"))
        summ.append([spec, total, len(rs), len(tables), sum(1 for r in rs if int(r["enum_count"]) > 0),
                     numeric, "; ".join(f"{k} {v}" for k, v in sorted(ids.items()))])
    vol.sort(key=lambda r: -r[2 + len(years)])
    summ.sort(key=lambda r: -r[1])
    with open(os.path.join(outDir, "volume-by-spec.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spec", "submission_types", *[f"filings_{y}" for y in years], "filings", "xbrl_filings",
                    "max_distinct_ciks_one_type", "types_not_filed"])
        w.writerows(vol)
    with open(os.path.join(outDir, "specs-summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spec", "filings", "body_data_points", "tables", "enumerated", "numeric", "identifier_leaves"])
        w.writerows(summ)
    allFilings = sum(int(r["filings"]) for r in counts.values())
    xmlFilings = sum(r[2 + len(years)] for r in vol)
    xbrlFilings = sum(int(r["xbrl_filings"]) for r in counts.values())
    print(f"filings (sum over form types) {allFilings}; XML-form {xmlFilings} ({xmlFilings / allFilings:.1%}); "
          f"with XBRL {xbrlFilings} ({xbrlFilings / allFilings:.1%})")


if __name__ == "__main__":
    main()
