#!/usr/bin/env python3
"""Aggregate ccScan.py output: OUTDIR/rows-*.csv -> per-filing.csv, aggregate.csv, by-form.csv, aggregate.md

  ccAggregate.py OUTDIR
"""
import csv, glob, statistics, sys
from collections import Counter, defaultdict

GROUPS = [("10-K", {"10-K"}), ("10-K/A", {"10-K/A"}), ("10-Q", {"10-Q"}), ("10-Q/A", {"10-Q/A"}),
          ("20-F", {"20-F"}), ("40-F", {"40-F"}), ("6-K", {"6-K"}), ("8-K", {"8-K"}),
          ("N-CSR/N-CSRS", {"N-CSR", "N-CSRS", "N-CSR/A", "N-CSRS/A"}), ("485BPOS/497", {"485BPOS", "497"}),
          ("S-1/F-1", {"S-1", "S-1/A", "F-1", "F-1/A"}), ("SD", {"SD"})]
FEE = "fee exhibits (EX-FILING FEES)"
INTS = ["docs", "ns_fallback", "facts", "numeric", "nil", "custom_facts", "custom_numeric", "concepts",
        "custom_concepts", "std_facts_custom_member", "facts_custom_axis", "usgaap_facts", "usgaap_numeric",
        "usgaap_num_trait", "usgaap_num_cs", "usgaap_num_cde", "usgaap_concepts", "usgaap_concepts_not2026",
        "usgaap_facts_not2026", "srt_numeric", "srt_num_trait", "srt_num_cs", "ffd_facts", "unresolved_ctx"]


def group(r):
    if r["part"] == "fee":
        return FEE
    for g, forms in GROUPS:
        if r["form"] in forms:
            return g
    return "other"


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "–"


def stats(rows):
    s = {k: sum(r[k] for r in rows) for k in INTS}
    shares = [r["custom_numeric"] / r["numeric"] for r in rows if r["numeric"]]
    std = s["facts"] - s["custom_facts"]
    return {"filings": len(rows), "facts": s["facts"], "numeric_facts": s["numeric"],
            "custom_share_all": pct(s["custom_facts"], s["facts"]),
            "custom_share_numeric": pct(s["custom_numeric"], s["numeric"]),
            "median_filing_custom_share_numeric": f"{100 * statistics.median(shares):.1f}%" if shares else "–",
            "std_facts_with_custom_member": pct(s["std_facts_custom_member"], std),
            "facts_on_custom_axis": pct(s["facts_custom_axis"], s["facts"]),
            "usgaap_numeric_facts": s["usgaap_numeric"],
            "usgaap_num_trait": pct(s["usgaap_num_trait"], s["usgaap_numeric"]),
            "usgaap_num_class_subclass": pct(s["usgaap_num_cs"], s["usgaap_numeric"]),
            "usgaap_num_dim_equiv": pct(s["usgaap_num_cde"], s["usgaap_numeric"]),
            "usgaap_names_not_in_2026": pct(s["usgaap_concepts_not2026"], s["usgaap_concepts"]),
            "usgaap_facts_not_in_2026": pct(s["usgaap_facts_not2026"], s["usgaap_facts"]),
            "srt_num_trait": pct(s["srt_num_trait"], s["srt_numeric"]),
            "ns_fallback_filings": s["ns_fallback"]}


def main():
    out = sys.argv[1]
    rows, errors = [], []
    for fn in sorted(glob.glob(f"{out}/rows-*.csv")):
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            (errors if r["error"] else rows).append(r)
    cols = list(rows[0].keys())
    for r in rows:
        for k in INTS:
            r[k] = int(r[k] or 0)
    rows.sort(key=lambda r: (r["filingDate"], r["accession"], r["part"]))
    with open(f"{out}/../per-filing.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
        w.writerows(errors)

    byG = defaultdict(list)
    for r in rows:
        byG[group(r)].append(r)
    order = [g for g, _ in GROUPS] + [FEE, "other"]
    table = [("all rows", stats(rows))] + [(g, stats(byG[g])) for g in order if byG[g]]
    for f in ("10-K", "10-Q"):
        years = defaultdict(list)
        for r in byG[f]:
            years[r["filingDate"][:4]].append(r)
        table += [(f"{f} filed {y}", stats(years[y])) for y in sorted(years)]
    hdr = list(table[0][1].keys())
    with open(f"{out}/../aggregate.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["row"] + hdr)
        for g, s in table:
            w.writerow([g] + [s[k] for k in hdr])
    byForm = defaultdict(list)
    for r in rows:
        byForm[(r["form"], r["part"])].append(r)
    with open(f"{out}/../by-form.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["form", "part"] + hdr)
        for (f, p), rs in sorted(byForm.items(), key=lambda kv: -len(kv[1])):
            s = stats(rs)
            w.writerow([f, p] + [s[k] for k in hdr])

    accs = {r["accession"] for r in rows} | {r["accession"] for r in errors}
    dates = sorted(r["filingDate"] for r in rows)
    mains = [r for r in rows if r["part"] == "main"]
    dis = Counter((r["form"], r["dei_doctype"]) for r in mains if r["dei_doctype"] != r["form"])
    nDis = sum(dis.values())
    nFeeOnly = len({r["accession"] for r in rows if r["part"] == "fee"} - {r["accession"] for r in mains})
    usY = Counter(r["usgaap_year"] or "(none)" for r in mains)

    L = []
    L.append("# Custom-concept share of facts, cached EDGAR filings\n")
    L.append(f"Corpus: {len(accs):,} filings, filed {dates[0]} … {dates[-1]} (EDGAR monthly XBRL feeds 2024-01 … "
             f"2026-10: 379,220 accessions; 186 have no cached zip, 376 list no XBRL instance and were skipped). "
             f"{len(errors)} cached zips are corrupt (BadZipFile: " + ", ".join(e["accession"] for e in errors) +
             "), a cache gap, not refetched.\n")
    L.append("Form type from the RSS feed. A filing's fee-exhibit documents (ffd facts and no us-gaap facts) are "
             f"split out into the fee-exhibit row, so a filing can count in two rows. {nFeeOnly:,} filings carry "
             "only a fee exhibit. Form groups: N-CSR/N-CSRS includes /A; S-1/F-1 includes S-1/A and F-1/A; "
             "485BPOS/497 is exactly those two; other amendments (8-K/A, 20-F/A …) are under \"other\".\n")
    L.append("Custom = namespace is the targetNamespace of an .xsd in the zip. Fallback (no .xsd in the zip): host "
             "not fasb.org / xbrl.sec.gov / xbrl.ifrs.org / xbrl.org. Its use is the last column, and it is almost "
             "entirely fee-only filings. Facts are counted as reported, with no dedup; numeric counts include nil.\n")
    L.append("FASB meta columns: share of us-gaap numeric facts whose local name is in the 2026 trait-concept "
             "targets / class-subclass (source or target) / concept-dimensional-equivalent sources. Matched by "
             "local name across taxonomy years. \"not in 2026\" = distinct us-gaap local names per filing absent "
             "from us-gaap-2026.xsd, pooled.\n")
    short = [("filings", "filings"), ("custom_share_all", "custom % facts"),
             ("custom_share_numeric", "custom % numeric"), ("median_filing_custom_share_numeric",
             "median filing custom % numeric"), ("std_facts_with_custom_member", "std facts w/ custom member"),
             ("facts_on_custom_axis", "facts on custom axis"), ("usgaap_num_trait", "us-gaap num: trait"),
             ("usgaap_num_class_subclass", "class-subclass"), ("usgaap_num_dim_equiv", "dim-equiv"),
             ("usgaap_names_not_in_2026", "us-gaap names not in 2026"), ("ns_fallback_filings", "fallback")]
    L.append("| row | " + " | ".join(h for _, h in short) + " |")
    L.append("|---|" + "---:|" * len(short))
    for g, s in table:
        L.append(f"| {g} | " + " | ".join(f"{s[k]:,}" if isinstance(s[k], int) else s[k] for k, _ in short) + " |")
    L.append("")
    L.append("8-K: most 8-Ks carry only cover-page dei facts (median custom share 0). The 14.0% numeric custom share "
             "comes from the minority with earnings or financial-statement exhibits. N-CSR and 485BPOS/497 facts are "
             "oef/rr/dei standard concepts placed on fund/class custom members, hence ~98% custom-member.\n")
    L.append(f"srt numeric facts in the 2026 srt trait set: {stats(rows)['srt_num_trait']} (pooled, all rows).\n")
    L.append(f"RSS form vs dei:DocumentType (main part): {nDis:,} of {len(mains):,} differ. Top pairs:\n")
    L.append("| RSS form | dei:DocumentType | filings |")
    L.append("|---|---|---:|")
    for (f, d), n in dis.most_common(15):
        L.append(f"| {f} | {d or '(none)'} | {n:,} |")
    L.append("")
    L.append("us-gaap namespace year (main part): " + ", ".join(f"{y} {n:,}" for y, n in sorted(usY.items())) + "\n")
    L.append("Files: per-filing.csv (one row per filing and part), aggregate.csv (all columns, counts included), "
             "by-form.csv (every RSS form type), ccScan.py, ccAggregate.py.")
    open(f"{out}/../aggregate.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


main()
