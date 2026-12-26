#!/usr/bin/env python3
"""Write the stage 5 URL list: the documents of a seeded sample of stage 4 filings, each with the filing
whose structured data it should repeat, to test whether the document's values can be found in that data.

  stage5Urls.py STAGE4_DIR FULL_INDEX_DIR OUT_URLS OUT_SAMPLE [--candidates OUT_CANDIDATE_URLS]
                [--per-test 50] [--seed 20261225] [--years 2024 2025 2026] [--window 400]

STAGE4_DIR holds the stage 4 sample.csv and documents.csv. Three tests:
  nport  NPORT-P filings carrying an NPORT-EX schedule: the schedule (HTML) and the N-PORT XML of the
         same filing
  ars    ARS filings: the annual report (PDF or HTML) and the XBRL of the same filer's 10-K filed in
         the window before it (up to 30 days after)
  497k   497K filings: the summary prospectus (HTML) and the XBRL of the same filer's 485BPOS filed in
         the window before it (up to 3 days after)
The paired filing is the latest one in xbrl.idx inside the window; filings with none are left out.
A trust often files a separate 485BPOS for each fund, so the latest one may not cover the 497K's fund:
with --candidates, every 485BPOS of the filer inside the window is also listed (pair_candidates, latest
first) and their zips are written to that file; valueOverlap.py then uses the latest that names one of
the 497K's classes or series. Each
test is seeded on its own and takes --per-test filings, or all if fewer. XBRL is fetched as the
filing's <accession>-xbrl.zip, the archive EDGAR publishes for every XBRL filing.
"""
import argparse, csv, datetime, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formIndexCensus import accession  # noqa: E402

SEC = "https://www.sec.gov"
TESTS = {  # test: (stage 4 form, document types to fetch, paired form, days after allowed)
    "nport": ("NPORT-P", ("NPORT-P", "NPORT-EX"), None, 0),
    "ars": ("ARS", ("ARS",), "10-K", 30),
    "497k": ("497K", ("497K",), "485BPOS", 3),
}


def xbrlFilings(fullIndex, years, forms):
    """{(cik, form): [(date, accession)]} from xbrl.idx."""
    out = {}
    for y in years:
        for q in range(1, 5):
            path = os.path.join(fullIndex, y, f"QTR{q}", "xbrl.idx")
            started = False
            for line in open(path, encoding="latin-1"):
                if not started:
                    started = line.startswith("-----")
                    continue
                parts = line.rstrip("\n").split("|")
                if len(parts) == 5 and parts[2] in forms:
                    out.setdefault((parts[0], parts[2]), []).append((parts[3], accession(parts[4])))
    return out


def zipUrl(cik, acc):
    return f"{SEC}/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}-xbrl.zip"


def day(s):
    return datetime.date.fromisoformat(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage4")
    ap.add_argument("fullIndex")
    ap.add_argument("outUrls")
    ap.add_argument("outSample")
    ap.add_argument("--per-test", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261225)
    ap.add_argument("--years", nargs="+", default=["2024", "2025", "2026"])
    ap.add_argument("--window", type=int, default=400, help="days before the filing to look for its pair")
    ap.add_argument("--candidates", help="write the zips of every 485BPOS candidate pair here")
    a = ap.parse_args()

    sample = {r["accession"]: r for r in csv.DictReader(open(os.path.join(a.stage4, "sample.csv")))}
    docs = {}
    for d in csv.DictReader(open(os.path.join(a.stage4, "documents.csv"))):
        docs.setdefault(d["accession"], []).append(d)
    pairs = xbrlFilings(a.fullIndex, a.years, {t[2] for t in TESTS.values() if t[2]})

    urls, rows, candidateUrls = [], [], []
    for test, (form, types, pairForm, after) in TESTS.items():
        candidates = []
        for acc, s in sorted(sample.items()):
            if s["form"] != form:
                continue
            wanted = [d for d in docs.get(acc, []) if d["type"] in types]
            if {d["type"] for d in wanted} != set(types):  # every document type the test needs
                continue
            files = [d["file"] for d in wanted]
            pair, inWindow = None, []
            if pairForm:
                d0 = day(s["date"])
                inWindow = [(dt, pa) for dt, pa in pairs.get((s["cik"], pairForm), [])
                            if -a.window <= (day(dt) - d0).days <= after]
                if not inWindow:
                    continue
                pair = max(inWindow)
            candidates.append((acc, s, files, pair, sorted(inWindow, reverse=True)))
        rng = random.Random(f"{a.seed}:stage5:{test}")
        chosen = sorted(rng.sample(candidates, min(a.per_test, len(candidates))), key=lambda c: c[0])
        print(f"{test}: {len(candidates)} candidates, {len(chosen)} chosen", file=sys.stderr)
        for acc, s, files, pair, inWindow in chosen:
            folder = s["url"].rsplit("/", 1)[0]
            urls += [f"{folder}/{f}" for f in files]
            row = {"test": test, "form": form, "accession": acc, "cik": s["cik"], "date": s["date"],
                   "files": " ".join(files), "pair_form": "", "pair_accession": "", "pair_date": "",
                   "days_apart": "", "pair_url": "", "pair_candidates": ""}
            if pair:
                dt, pa = pair
                pairUrl = zipUrl(s["cik"], pa)
                urls.append(pairUrl)
                row.update(pair_form=pairForm, pair_accession=pa, pair_date=dt,
                           days_apart=(day(s["date"]) - day(dt)).days, pair_url=pairUrl)
                if test == "497k":
                    row["pair_candidates"] = " ".join(pa for _, pa in inWindow)
                    candidateUrls += [zipUrl(s["cik"], pa) for _, pa in inWindow[1:]]
            rows.append(row)

    with open(a.outUrls, "w") as f:
        f.write("".join(u + "\n" for u in dict.fromkeys(urls)))
    if a.candidates:
        with open(a.candidates, "w") as f:
            f.write("".join(u + "\n" for u in dict.fromkeys(candidateUrls) if u not in set(urls)))
    with open(a.outSample, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
