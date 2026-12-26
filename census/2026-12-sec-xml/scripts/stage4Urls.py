#!/usr/bin/env python3
"""Write the stage 4 URL list: EDGAR filing-index pages for a seeded random sample of filings, to see
which documents travel with each filing.

  stage4Urls.py FULL_INDEX_DIR VOLUME_BY_SPEC FORM_STRUCTURE OUT_URLS OUT_SAMPLE
                [--per-form 100] [--min-filings 50] [--seed 20261225] [--years 2024 2025 2026]

Two groups are sampled, from every filing in the years given:
  xml       each submission type of an XML technical specification (stage 2 volume-by-spec.csv)
  untagged  each form type of FORM_STRUCTURE whose tier is xbrl-form, xml-legacy or companion, drawn
            only from its filings that are not in xbrl.idx
Each form type is seeded on its own. Form types with fewer than --min-filings filings in the group are left out. The filing-index page
(edgar/data/<cik>/<accession without dashes>/<accession>-index.htm) lists each document of the filing
with its type, description, file name and size.
"""
import argparse, csv, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formIndexCensus import ROW, readXbrlIdx  # noqa: E402

SEC = "https://www.sec.gov"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fullIndex")
    ap.add_argument("volumeBySpec")
    ap.add_argument("formStructure")
    ap.add_argument("outUrls")
    ap.add_argument("outSample")
    ap.add_argument("--per-form", type=int, default=100)
    ap.add_argument("--min-filings", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261225)
    ap.add_argument("--years", nargs="+", default=["2024", "2025", "2026"])
    a = ap.parse_args()

    specTypes = [" " + r["submission_types"] + " " for r in csv.DictReader(open(a.volumeBySpec))]
    tier = {r["form"]: r["tier"] for r in csv.DictReader(open(a.formStructure))}
    quarters = [os.path.join(a.fullIndex, y, f"QTR{q}") for y in a.years for q in range(1, 5)]
    xbrl = set()
    for qd in quarters:
        if os.path.exists(os.path.join(qd, "xbrl.idx")):
            xbrl.update(readXbrlIdx(os.path.join(qd, "xbrl.idx")))
    pop = {"xml": {}, "untagged": {}}  # group -> form -> {accession: (cik, date)}
    for qd in quarters:
        path = os.path.join(qd, "form.idx")
        if not os.path.exists(path):
            continue
        started = False
        for line in open(path, encoding="latin-1"):
            if not started:
                started = line.startswith("-----")
                continue
            m = ROW.match(line.rstrip("\n"))
            if not m:
                continue
            form = m["form"].strip()
            acc = os.path.basename(m["file"]).rsplit(".", 1)[0]
            cik = m["file"].split("/")[2]  # the filer folder the accession was filed under
            if any(" " + form + " " in s for s in specTypes):
                group = "xml"
            elif tier.get(form) in ("xbrl-form", "xml-legacy", "companion") and acc not in xbrl:
                group = "untagged"
            else:
                continue
            pop[group].setdefault(form, {}).setdefault(acc, (cik, m["date"]))
    with open(a.outUrls, "w") as fu, open(a.outSample, "w", newline="") as fs:
        w = csv.writer(fs)
        w.writerow(["group", "form", "population", "accession", "cik", "date", "url"])
        fu.write(f"# Stage 4: filing-index pages, {a.per_form} per form type, seed {a.seed}\n")
        for group in ("xml", "untagged"):
            for form in sorted(pop[group]):
                accs = pop[group][form]
                if len(accs) < a.min_filings:
                    continue
                rng = random.Random(f"{a.seed}:{group}:{form}")  # per form, so adding a form changes no other sample
                pick = sorted(rng.sample(sorted(accs), min(a.per_form, len(accs))))
                fu.write(f"\n# {group}: {form}, {len(pick)} of {len(accs)}\n")
                for acc in pick:
                    cik, date = accs[acc]
                    url = f"{SEC}/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}-index.htm"
                    fu.write(url + "\n")
                    w.writerow([group, form, len(accs), acc, cik, date, url])
    for group in pop:
        kept = {f: len(v) for f, v in pop[group].items() if len(v) >= a.min_filings}
        print(group, len(kept), "form types,", sum(min(a.per_form, n) for n in kept.values()), "pages")


if __name__ == "__main__":
    main()
