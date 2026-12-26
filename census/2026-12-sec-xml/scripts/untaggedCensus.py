#!/usr/bin/env python3
"""Stage 4a: filings with neither an XML form nor XBRL, by form type, against the structure that exists
for the form.

  untaggedCensus.py BY_FORM VOLUME_BY_SPEC FORM_STRUCTURE OUT_DIR

BY_FORM is stage 1 by-form-type.csv; VOLUME_BY_SPEC is stage 2 volume-by-spec.csv, whose submission
types are the XML forms; FORM_STRUCTURE is the hand-made form-structure.csv, one row per form type:
  xbrl-form   other filings of the form carry XBRL under the taxonomies named
  xml-legacy  the form is now filed as XML under the spec named
  companion   no XBRL or XML of its own, but its content is covered by a taxonomy or spec used by a
              related form
  none        no published structure (correspondence, notices, SEC actions, communications)
Form types not in the file are "unclassified". Writes untagged-by-form.csv and untagged-by-tier.csv.
"""
import argparse, collections, csv, os

TIERS = ["xbrl-form", "xml-legacy", "companion", "none", "unclassified"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("byForm")
    ap.add_argument("volumeBySpec")
    ap.add_argument("formStructure")
    ap.add_argument("outDir")
    a = ap.parse_args()
    specTypes = [" " + r["submission_types"] + " " for r in csv.DictReader(open(a.volumeBySpec))]
    structure = {r["form"]: r for r in csv.DictReader(open(a.formStructure))}
    os.makedirs(a.outDir, exist_ok=True)
    rows, total, xmlCount, xbrlCount = [], 0, 0, 0
    for r in csv.DictReader(open(a.byForm)):
        n, x = int(r["filings"]), int(r["xbrl_filings"])
        total += n
        if any(" " + r["form"] + " " in s for s in specTypes):
            xmlCount += n
            continue
        xbrlCount += x
        if n - x == 0:
            continue
        s = structure.get(r["form"], {})
        rows.append({"form": r["form"], "tier": s.get("tier", "unclassified"),
                     "structure": s.get("structure", ""), "untagged": n - x, "filings": n,
                     "xbrl_share": r["xbrl_share"], "note": s.get("note", "")})
    rows.sort(key=lambda r: -r["untagged"])
    with open(os.path.join(a.outDir, "untagged-by-form.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    byTier = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        byTier[r["tier"]][0] += r["untagged"]
        byTier[r["tier"]][1] += 1
    untagged = sum(r["untagged"] for r in rows)
    with open(os.path.join(a.outDir, "untagged-by-tier.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tier", "form_types", "untagged_filings", "share_of_untagged", "share_of_all"])
        for t in TIERS:
            n, k = byTier[t]
            w.writerow([t, k, n, f"{n / untagged:.4f}", f"{n / total:.4f}"])
        w.writerow(["all", len(rows), untagged, "1.0000", f"{untagged / total:.4f}"])
    print(f"filings {total} (form-type sum), xml {xmlCount}, xbrl {xbrlCount}, untagged {untagged}")


if __name__ == "__main__":
    main()
