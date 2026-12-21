#!/usr/bin/env python3
"""Subset the feed index to the IFRS-basis filings found by the FASB section-match run.

    makeIfrsFeed.py feed.tsv fasb-section-match/per-filing-final.csv fasb-section-match/ifrs/feed-ifrs.tsv

A filing is IFRS-basis when smScanFinal.py recorded basis=ifrs for it (ifrs-full facts, no us-gaap facts).
Feed order is kept.
"""
import csv, sys

feed, perFiling, out = sys.argv[1:4]
ifrs = {r["accession"] for r in csv.DictReader(open(perFiling, newline="", encoding="utf-8")) if r["basis"] == "ifrs"}
with open(feed, newline="", encoding="utf-8") as fh, open(out, "w", newline="", encoding="utf-8") as of:
    rd = csv.DictReader(fh, delimiter="\t")
    w = csv.DictWriter(of, fieldnames=rd.fieldnames, delimiter="\t", lineterminator="\n")
    w.writeheader()
    n = 0
    for r in rd:
        if r["accession"] in ifrs:
            w.writerow(r)
            n += 1
print(out, n, "IFRS-basis filings")
