#!/usr/bin/env python3
"""Stage 1: EDGAR filings by form type, from the quarterly full-index files, split into XBRL and other.

  formIndexCensus.py FULL_INDEX_DIR OUT.csv [--years 2024 2025 2026]

FULL_INDEX_DIR is the folder holding YYYY/QTRn/form.idx and xbrl.idx, as fetched by fetchList.py
(for example <cache>/https/www.sec.gov/Archives/edgar/full-index). form.idx has one row per filer of
a filing, so a Form 4 naming an issuer and a reporting owner appears twice: filings are counted as
distinct accession numbers, taken from the file name. xbrl.idx lists the accessions that carry XBRL.

Output columns: form, filings per year, filings, xbrl_filings, xbrl_share, filer_rows, distinct_ciks.
Amendments are kept as their own form types (4/A, D/A); a grouping is left to the reader.
"""
import argparse, collections, csv, os, re, sys

ROW = re.compile(r"^(?P<form>.+?)\s{2,}(?P<company>.+?)\s+(?P<cik>\d+)\s+(?P<date>\d{4}-\d\d-\d\d)\s+(?P<file>\S+)\s*$")


def accession(fileName):
    """edgar/data/1084869/0001437749-24-003683.txt -> 0001437749-24-003683"""
    return os.path.basename(fileName).rsplit(".", 1)[0]


def readFormIdx(path):
    started = False
    with open(path, encoding="latin-1") as f:
        for line in f:
            if not started:
                started = line.startswith("-----")
                continue
            m = ROW.match(line.rstrip("\n"))
            if m:
                yield m["form"].strip(), m["cik"], m["date"], accession(m["file"])


def readXbrlIdx(path):
    started = False
    with open(path, encoding="latin-1") as f:
        for line in f:
            if not started:
                started = line.startswith("-----")
                continue
            parts = line.rstrip("\n").split("|")
            if len(parts) == 5:
                yield accession(parts[4])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fullIndex")
    ap.add_argument("out")
    ap.add_argument("--years", nargs="+", default=["2024", "2025", "2026"])
    a = ap.parse_args()

    xbrl = set()
    byForm = collections.defaultdict(lambda: {"acc": set(), "rows": 0, "ciks": set(),
                                              "year": collections.defaultdict(set)})
    quarters = []
    for y in a.years:
        for q in range(1, 5):
            d = os.path.join(a.fullIndex, y, f"QTR{q}")
            fi, xi = os.path.join(d, "form.idx"), os.path.join(d, "xbrl.idx")
            if not os.path.exists(fi):
                print(f"missing {fi}", file=sys.stderr)
                continue
            quarters.append(f"{y}Q{q}")
            for form, cik, date, acc in readFormIdx(fi):
                r = byForm[form]
                r["acc"].add(acc); r["rows"] += 1; r["ciks"].add(cik); r["year"][date[:4]].add(acc)
            if os.path.exists(xi):
                xbrl.update(readXbrlIdx(xi))
            else:
                print(f"missing {xi}", file=sys.stderr)

    years = sorted({y for r in byForm.values() for y in r["year"]})
    rows = []
    for form, r in byForm.items():
        n = len(r["acc"]); nx = len(r["acc"] & xbrl)
        rows.append([form] + [len(r["year"][y]) for y in years] +
                    [n, nx, f"{nx / n:.4f}", r["rows"], len(r["ciks"])])
    rows.sort(key=lambda x: -x[len(years) + 1])
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["form"] + [f"filings_{y}" for y in years] +
                   ["filings", "xbrl_filings", "xbrl_share", "filer_rows", "distinct_ciks"])
        w.writerows(rows)
    allAcc = set().union(*(r["acc"] for r in byForm.values()))
    print(f"quarters {quarters[0]}..{quarters[-1]} ({len(quarters)}); form types {len(rows)}; "
          f"filings {len(allAcc)}; with XBRL {len(allAcc & xbrl)}")


if __name__ == "__main__":
    main()
