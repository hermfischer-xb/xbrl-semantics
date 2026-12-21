#!/usr/bin/env python3
"""Aggregate the IFRS section-match run (out-ifrs/, smScanIfrs.py) into *-ifrs files in this folder, with the
us-gaap-basis 20-F / 40-F / 6-K rows of the final FASB run (../per-filing-final.csv) alongside for comparison.

  smAggregateIfrs.py out-ifrs

Uses statsAB / statsC from ../smAggregateFinal.py unchanged, so definitions match aggregate-final.md.
"""
import csv, glob, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)
from smScanIfrs import c4norm, c4sing, loadTitles, TITLE_TOPIC_S, TITLE_TOPIC_P  # noqa: E402

_src = open(os.path.join(PARENT, "smAggregateFinal.py")).read()
_ns = {"__file__": os.path.join(PARENT, "smAggregateFinal.py"), "__name__": "smAggregateFinal_lib"}
exec(compile(_src[: _src.rindex("\nmain()")], "smAggregateFinal.py", "exec"), _ns)
statsAB, statsC, pct = _ns["statsAB"], _ns["statsC"], _ns["pct"]
STRCOLS = {"best_units", "suffix_reclass", "ifrs_years", "secs", "error"}
STM_NAMES = {"sfp": "statement of financial position", "soi": "profit or loss", "soc": "comprehensive income (OCI)",
             "scf": "cash flows", "she": "changes in equity"}


def load(paths):
    rows, errors, cols = [], [], None
    for fn in paths:
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            cols = cols or list(r.keys())
            (errors if r["error"] else rows).append(r)
    for r in rows:
        for k in cols[7:]:
            if k not in STRCOLS:
                r[k] = int(r[k] or 0)
    return rows, errors, cols


def c4n(rs):
    u = sum(r["c_disc_unaligned"] for r in rs)
    return {k: pct(sum(r.get(k, 0) for r in rs), u) if "c4n" in rs[0] else "–" for k in ("c4n", "c4sn", "c4pn")} \
        if rs else {"c4n": "–", "c4sn": "–", "c4pn": "–"}


def extra(rs):
    s = Counter()
    years = Counter()
    for r in rs:
        for k in ("numeric", "custom_numeric", "ifrs_concepts", "ifrs_concepts_not2025"):
            s[k] += r.get(k, 0)
        for y in filter(None, r.get("ifrs_years", "").split("|")):
            years[y] += 1
    return {"custom_share_numeric": pct(s["custom_numeric"], s["numeric"]),
            "ifrs_names_not_2025": pct(s["ifrs_concepts_not2025"], s["ifrs_concepts"]) if s["ifrs_concepts"] else "–",
            "ifrs_years": ", ".join(f"{y} {n:,}" for y, n in sorted(years.items())) or "–"}


def main():
    out = sys.argv[1]
    loadTitles()
    rows, errors, cols = load(sorted(glob.glob(f"{HERE}/{out}/filings-*.csv")))
    rows.sort(key=lambda r: (r["filingDate"], r["accession"]))
    with open(f"{HERE}/per-filing-ifrs.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
        w.writerows(errors)
    with open(f"{HERE}/sections-sample-ifrs.csv", "w", newline="", encoding="utf-8") as fh:
        w = None
        for fn in sorted(glob.glob(f"{HERE}/{out}/sections-*.csv")):
            for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
                if w is None:
                    w = csv.DictWriter(fh, fieldnames=list(r.keys()))
                    w.writeheader()
                w.writerow(r)
    ifrsRows = [r for r in rows if r["basis"] == "ifrs"]
    nonIfrs = len(rows) - len(ifrsRows)
    by = defaultdict(list)
    for r in ifrsRows:
        by[r["group"] if r["group"] in ("20-F", "40-F", "6-K") else "other"].append(r)
    fasb, _, _ = load([f"{PARENT}/per-filing-final.csv"])
    fby = defaultdict(list)
    for r in fasb:
        if r["basis"] == "us-gaap" and r["group"] in ("20-F", "40-F", "6-K"):
            fby[r["group"]].append(r)
    table = [(f"{g} ifrs", by[g]) for g in ("20-F", "40-F", "6-K", "other")] + [("all ifrs", ifrsRows)]
    cmp = [(f"{g} us-gaap (FASB final)", fby[g]) for g in ("20-F", "40-F", "6-K")]
    with open(f"{HERE}/aggregate-ifrs.csv", "w", newline="", encoding="utf-8") as fh:
        w = None
        for g, rs in table + cmp:
            s = {**statsC(rs), **extra(rs)}
            if w is None:
                w = csv.writer(fh)
                w.writerow(["row"] + list(s))
            w.writerow([g] + list(s.values()))
    for name, P in (("a", ""), ("b", "b_")):
        with open(f"{HERE}/aggregate-ifrs-{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = None
            for g, rs in table + cmp:
                s = statsAB(rs, P)
                if w is None:
                    w = csv.writer(fh)
                    w.writerow(["row"] + list(s))
                w.writerow([g] + list(s.values()))
    # best units (A) with labels
    titles = defaultdict(list)
    for e in json.load(open(f"{HERE}/ifrs-networks-2025.json")):
        titles[e["topic"]].append(e["title"])
    label = lambda u: STM_NAMES.get(u) or min(titles.get(u, [u]), key=len)
    bu = Counter()
    for r in ifrsRows:
        for part in filter(None, r["best_units"].split(";")):
            u, n = part.rsplit(":", 1)
            bu[u] += int(n)
    nBest = sum(bu.values())
    with open(f"{HERE}/best-units-ifrs.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["unit", "label", "sections", "share"])
        for u, n in bu.most_common():
            w.writerow([u, label(u), n, f"{100 * n / nBest:.2f}%"])
    # c4 variants with the IFRS "Notes - " title prefix removed (every IFRS network title carries it, so the
    # as-defined c4/c4s/c4p can't match a filer title); computed per unaligned section from the ctitles records
    import re as _re
    strip = lambda t: _re.sub(r"^\s*notes\s*-\s*", "", t, flags=_re.I)
    N4, N4S, N4P = {}, {}, {}
    for e in json.load(open(f"{HERE}/ifrs-networks-2025.json")):
        if e["topic"].startswith("dis-") and not e.get("catalog"):
            n = c4norm(strip(e["title"]))
            N4.setdefault(n, e["topic"])
            N4S.setdefault(c4sing(n), e["topic"])
            N4P.setdefault(c4sing(c4norm(strip(e["title"]).split(",")[0])), e["topic"])
    hitsByAcc = defaultdict(lambda: [0, 0, 0])
    for fn in glob.glob(f"{HERE}/{out}/ctitles-*.tsv"):
        for line in open(fn, encoding="utf-8"):
            acc, grp, t = line.rstrip("\n").split("\t", 2)
            k = c4norm(t)
            h = hitsByAcc[acc]
            h[0] += k in N4
            h[1] += c4sing(k) in N4S
            h[2] += c4sing(k) in N4P
    for r in rows:
        r["c4n"], r["c4sn"], r["c4pn"] = hitsByAcc[r["accession"]] if r["accession"] in hitsByAcc else (0, 0, 0)
    ifrsAcc = {r["accession"] for r in ifrsRows}
    ct, ctf = Counter(), defaultdict(set)
    for fn in glob.glob(f"{HERE}/{out}/ctitles-*.tsv"):
        for line in open(fn, encoding="utf-8"):
            acc, grp, t = line.rstrip("\n").split("\t", 2)
            if acc in ifrsAcc:
                ct[t] += 1
                ctf[t].add(acc)
    with open(f"{HERE}/c-unaligned-titles-ifrs.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["title", "sections", "filings", "c4s_topic", "c4p_topic"])
        for t, n in ct.most_common():
            k = c4sing(c4norm(t))
            w.writerow([t, n, len(ctf[t]), TITLE_TOPIC_S.get(k, ""), TITLE_TOPIC_P.get(k, "")])

    def md(cols, fn):
        L = ["| row | " + " | ".join(h for _, h in cols) + " |", "|---|" + "---:|" * len(cols)]
        for g, rs in table + cmp:
            s = fn(rs)
            L.append(f"| {g} | " + " | ".join(f"{s[k]:,}" if isinstance(s[k], int) else s[k] for k, _ in cols) + " |")
        return L

    L = ["# IFRS-basis filings vs IFRS 2025 networks (final A/B/C scoring)\n"]
    L.append(f"IFRS-basis filings: {len(ifrsRows):,} (basis from the final FASB run: ifrs when ifrs-full holds more numeric "
             f"facts than us-gaap). Rescanned with smScanIfrs.py; {len(errors)} errors, {nonIfrs} changed basis. "
             "Changes from final: S_std = ifrs-full items scored against ifrs-networks-2025.json (57 networks); text "
             "blocks are names ending \"Explanatory\", with topics from the networks they were injected into; variant B "
             "drops the dis-ifrs800500 catalog; soi title keywords add \"profit or loss\" / \"profit and loss\" "
             "(\"comprehensive\" still wins → soc); the C title route counts for ifrs-basis filings. Suffixes, ties and "
             "everything else are as in final. \"other ifrs\" = every IFRS-basis filing outside 20-F/40-F/6-K (20-F/A, "
             "6-K/A, 40-F/A, F-1, F-4, POS AM, 424B3 …). The us-gaap rows are copied from the final FASB run for "
             "comparison and were not rerun.\n")
    L.append("## Section alignment (C)\n")
    L += md([("filings", "filings"), ("stmt_aligned", "statements aligned"), ("stmt_type_only", "statements type only"),
             ("paren_aligned", "parenthetical aligned"), ("notes_aligned", "Notes aligned"),
             ("tdp_aligned", "T/D/P aligned"), ("tdp_own_strong", "T/D/P own strong"),
             ("tdp_inherited", "T/D/P inherited"), ("tdp_not_aligned", "T/D/P not aligned"),
             ("disc_aligned", "all disclosures aligned")], statsC)
    L.append("\n## Fact weighting (C)\n")
    L += md([("filings", "filings"), ("num_in_aligned", "numeric facts in an aligned section"),
             ("custom_num_in_aligned", "custom numeric facts in an aligned section"),
             ("num_in_own_strong", "numeric, own-strong only"),
             ("custom_num_in_own_strong", "custom numeric, own-strong only"),
             ("unaligned_disc", "unaligned disclosure sections"), ("c4_share", "c4"), ("c4s_share", "c4s"),
             ("c4p_share", "c4p")], statsC)
    L.append("\nc4 / c4s / c4p as defined compare against the full IFRS network titles, all of which start "
             "\"Notes - \", so they barely match. With that prefix removed (computed from the unaligned-section "
             "records; not counted as aligned):\n")
    L += md([("c4n", "c4 (prefix removed)"), ("c4sn", "c4s (prefix removed)"), ("c4pn", "c4p (prefix removed)")],
            c4n)
    L.append("\nWhy IFRS Notes align less: in the 5% sample, 1,518 of the 2,328 unaligned Notes sections hold exactly one "
             "ifrs-full item, a text block. Of the 775 text blocks in them, 770 are catalog-only, i.e. in [800500] but "
             "mapped to no topic: these are the IAS 1-referenced text blocks the network file leaves out "
             "(DisclosureOfBasisOfPreparationOfFinancialStatements, Borrowings, TradeAndOtherReceivables/Payables, "
             "AccountingJudgementsAndEstimates, CommitmentsAndContingentLiabilities, Revenue, CashAndCashEquivalents, "
             "FinancialRiskManagement, FinanceIncomeExpense, Provisions …). Mapping them to topics would align most "
             "of these Notes, and through inheritance their Tables/Details.\n")
    L.append("\n## Taxonomy facts\n")
    L += md([("custom_share_numeric", "custom share of numeric facts"),
             ("ifrs_names_not_2025", "ifrs-full local names not in IFRS 2025"), ("ifrs_years", "ifrs-full years (filings)")],
            extra)
    sA, sB = statsAB(ifrsRows, ""), statsAB(ifrsRows, "b_")
    L.append(f"\nA and B, all ifrs: statements strong A {sA['stmt_strong']} / B {sB['stmt_strong']}; disclosures strong "
             f"A {sA['disc_strong']} / B {sB['disc_strong']}; Notes strong A {sA['notes_strong']} / B {sB['notes_strong']}; "
             f"Notes with a text-block topic (B) {sB['notes_with_tb_topic']}; text-block agreement among strong sections "
             f"(B) {sB['tb_agree_strong']}; statement title agrees with best unit (strong, A) "
             f"{sA['stmt_title_agree_strong']}. Full rows are in aggregate-ifrs-a.csv / aggregate-ifrs-b.csv.\n")
    L.append(f"## Top 20 best units (variant A, ifrs rows; {nBest:,} sections)\n")
    L.append("| # | unit | label | sections | share |")
    L.append("|---:|---|---|---:|---:|")
    for i, (u, n) in enumerate(bu.most_common(20), 1):
        L.append(f"| {i} | {u} | {label(u)} | {n:,} | {100 * n / nBest:.1f}% |")
    L.append(f"\n## Top 30 titles of disclosure sections unaligned under C, ifrs rows ({sum(ct.values()):,} sections)\n")
    L.append("| # | title | sections | filings | c4s | c4p |")
    L.append("|---:|---|---:|---:|---|---|")
    for i, (t, n) in enumerate(ct.most_common(30), 1):
        k = c4sing(c4norm(t))
        L.append(f"| {i} | {t} | {n:,} | {len(ctf[t]):,} | {TITLE_TOPIC_S.get(k, '')} | {TITLE_TOPIC_P.get(k, '')} |")
    L.append("\nFiles (ifrs/): per-filing-ifrs.csv, sections-sample-ifrs.csv (5% sample), aggregate-ifrs.csv (C + taxonomy "
             "columns), aggregate-ifrs-a.csv / -b.csv, best-units-ifrs.csv, c-unaligned-titles-ifrs.csv, "
             "aggregate-ifrs.md, feed-ifrs.tsv, run-ifrs.sh, smAggregateIfrs.py; ../smScanIfrs.py.")
    open(f"{HERE}/aggregate-ifrs.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


main()
