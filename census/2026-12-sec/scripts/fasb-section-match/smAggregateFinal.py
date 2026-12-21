#!/usr/bin/env python3
"""FINAL aggregation from out-final/ (smScanFinal.py). Writes *-final files only; A, B and C files stay as they are.

  smAggregateFinal.py out-final

per-filing-final.csv, sections-sample-final.csv, aggregate-final-a.csv, aggregate-final-b.csv, aggregate-final-c.csv,
c-unaligned-titles-final.csv, suffix-reclass-final.csv, aggregate-final.md
"""
import csv, glob, os, statistics, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smScanFinal import c4norm, c4sing, loadTitles, TITLE_TOPIC_S, TITLE_TOPIC_P  # noqa: E402

ORDER = ["10-K", "10-K/A", "10-Q", "10-Q/A", "20-F us-gaap", "20-F ifrs", "40-F us-gaap", "40-F ifrs",
         "6-K us-gaap", "6-K ifrs", "8-K", "N-CSR/N-CSRS", "485BPOS/497", "S-1/F-1", "SD",
         "fee exhibits (EX-FILING FEES)", "other"]
UNSCORED = {"N-CSR/N-CSRS", "485BPOS/497", "fee exhibits (EX-FILING FEES)"}
SPLIT = {"20-F", "40-F", "6-K"}
STRCOLS = {"best_units", "suffix_reclass", "secs", "error"}


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "–"


def sums(rows):
    s = defaultdict(int)
    for r in rows:
        for k, v in r.items():
            if isinstance(v, int):
                s[k] += v
    return s


def statsAB(rows, P):
    s = sums(rows)
    st, ds, nt = s["stmt"], s["disc"], s["notes"]
    return {"filings": len(rows),
            "median_scored_sections": f"{statistics.median([r['scored'] for r in rows]):g}" if rows else "–",
            "stmt_strong": pct(s[P + "stmt_strong"], st), "stmt_weak": pct(s[P + "stmt_weak"], st),
            "stmt_none": pct(s[P + "stmt_none"], st),
            "stmt_title_agree_strong": pct(s[P + "stmt_strong_title_agree"], s[P + "stmt_strong_titled"]),
            "stmt_title_agree_all": pct(s[P + "stmt_title_agree"], s["stmt_titled"]),
            "disc_strong": pct(s[P + "disc_strong"], ds), "disc_weak": pct(s[P + "disc_weak"], ds),
            "disc_none": pct(s[P + "disc_none"], ds), "notes_sections": nt,
            "notes_strong": pct(s[P + "notes_strong"], nt), "notes_weak": pct(s[P + "notes_weak"], nt),
            "notes_none": pct(s[P + "notes_none"], nt),
            "tb_agree_strong": pct(s[P + "disc_strong_tb_agree"], s[P + "disc_strong_tb"]),
            "tb_agree_all": pct(s[P + "disc_tb_agree"], s[P + "disc_tb"]),
            "notes_with_tb_topic": pct(s[P + "notes_tb"], nt), "td_linked": pct(s["td_linked"], s["td"]),
            "td_linked_prefix": pct(s["td_linked_prefix"], s["td"]),
            "num_in_strong": pct(s[P + "num_in_strong"], s["numeric"]),
            "custom_num_in_strong": pct(s[P + "custom_num_in_strong"], s["custom_numeric"]),
            "num_in_no_section": pct(s["num_in_none"], s["numeric"])}


def statsC(rows):
    s = sums(rows)
    disc = s["c_disc_aligned"] + s["c_disc_unaligned"]
    return {"filings": len(rows),
            "stmt_sections": s["c_stmt"], "stmt_aligned": pct(s["c_stmt_aligned"], s["c_stmt"]),
            "stmt_type_only": pct(s["c_stmt_type_only"], s["c_stmt"]),
            "stmt_by_title": pct(s["c_stmt_by_title"], s["c_stmt"]), "stmt_by_unit": pct(s["c_stmt_by_unit"], s["c_stmt"]),
            "paren_sections": s["c_paren"], "paren_aligned": pct(s["c_paren_aligned"], s["c_paren"]),
            "paren_type_only": pct(s["c_paren_type_only"], s["c_paren"]),
            "notes_sections": s["c_notes"], "notes_aligned": pct(s["c_notes_aligned"], s["c_notes"]),
            "notes_by_strong": pct(s["c_notes_by_strong"], s["c_notes"]), "notes_by_tb": pct(s["c_notes_by_tb"], s["c_notes"]),
            "tdp_sections": s["c_tdp"], "tdp_aligned": pct(s["c_tdp_own"] + s["c_tdp_inherited"], s["c_tdp"]),
            "tdp_own_strong": pct(s["c_tdp_own"], s["c_tdp"]), "tdp_inherited": pct(s["c_tdp_inherited"], s["c_tdp"]),
            "tdp_inherited_exact": pct(s["c_tdp_inherited_exact"], s["c_tdp"]),
            "tdp_inherited_prefix": pct(s["c_tdp_inherited_prefix"], s["c_tdp"]),
            "tdp_not_aligned": pct(s["c_tdp"] - s["c_tdp_own"] - s["c_tdp_inherited"], s["c_tdp"]),
            "disc_sections": disc, "disc_aligned": pct(s["c_disc_aligned"], disc),
            "numeric_facts": s["numeric"], "custom_numeric_facts": s["custom_numeric"],
            "num_in_aligned": pct(s["c_num_in_aligned"], s["numeric"]),
            "custom_num_in_aligned": pct(s["c_custom_num_in_aligned"], s["custom_numeric"]),
            "num_in_own_strong": pct(s["c_num_in_own"], s["numeric"]),
            "custom_num_in_own_strong": pct(s["c_custom_num_in_own"], s["custom_numeric"]),
            "unaligned_disc": s["c_disc_unaligned"],
            "c4_hits": s["c_c4"], "c4_share": pct(s["c_c4"], s["c_disc_unaligned"]),
            "c4s_hits": s["c_c4s"], "c4s_share": pct(s["c_c4s"], s["c_disc_unaligned"]),
            "c4p_hits": s["c_c4p"], "c4p_share": pct(s["c_c4p"], s["c_disc_unaligned"])}


def load(path_glob):
    rows, errors, cols = [], [], None
    for fn in sorted(glob.glob(path_glob)):
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            cols = cols or list(r.keys())
            (errors if r["error"] else rows).append(r)
    for r in rows:
        for k in cols[7:]:
            if k not in STRCOLS:
                r[k] = int(r[k] or 0)
    return rows, errors, cols


def tableRowsOf(rows):
    byRow = defaultdict(list)
    for r in rows:
        byRow[f"{r['group']} {r['basis']}" if r["group"] in SPLIT else r["group"]].append(r)
    scored = [r for r in rows if r["group"] not in UNSCORED]
    tr = [("all scored rows", scored)] + [(g, byRow[g]) for g in ORDER if byRow[g]]
    for f in ("10-K", "10-Q"):
        ys = defaultdict(list)
        for r in byRow[f]:
            ys[r["filingDate"][:4]].append(r)
        tr += [(f"{f} filed {y}", ys[y]) for y in sorted(ys) if len(ys[y]) > 1]
    return tr, byRow


def main():
    out = sys.argv[1]
    top = os.path.dirname(os.path.abspath(out))
    loadTitles()
    rows, errors, cols = load(f"{out}/filings-*.csv")
    rows.sort(key=lambda r: (r["filingDate"], r["accession"]))
    with open(f"{top}/per-filing-final.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
        w.writerows(errors)
    with open(f"{top}/sections-sample-final.csv", "w", newline="", encoding="utf-8") as fh:
        w = None
        for fn in sorted(glob.glob(f"{out}/sections-*.csv")):
            for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
                if w is None:
                    w = csv.DictWriter(fh, fieldnames=list(r.keys()))
                    w.writeheader()
                w.writerow(r)
    tr, byRow = tableRowsOf(rows)
    for name, fn in (("a", lambda rs: statsAB(rs, "")), ("b", lambda rs: statsAB(rs, "b_")), ("c", statsC)):
        with open(f"{top}/aggregate-final-{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = None
            for g, rs in tr:
                s = fn(rs)
                if w is None:
                    w = csv.writer(fh)
                    w.writerow(["row"] + list(s))
                w.writerow([g] + list(s.values()))
    # suffix reclassification
    rc = Counter()
    for r in rows:
        for part in filter(None, r["suffix_reclass"].split(";")):
            k, n = part.rsplit(":", 1)
            rc[k] += int(n)
    with open(f"{top}/suffix-reclass-final.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "suffix", "sections"])
        for k, n in rc.most_common():
            w.writerow([{"D": "Disclosure", "S": "Statement"}[k[0]], k[2:], n])
    # ties: best_units vs the C run and the first run
    def bu(path):
        return {r["accession"]: r["best_units"] for fn in glob.glob(path)
                for r in csv.DictReader(open(fn, newline="", encoding="utf-8"))}
    buC, buA = bu(f"{top}/out-c/filings-*.csv"), bu(f"{top}/out/filings-*.csv")
    chC = sum(1 for r in rows if buC.get(r["accession"]) != r["best_units"])
    chA = sum(1 for r in rows if buA.get(r["accession"]) != r["best_units"])
    chAC = sum(1 for a in buC if buA.get(a) != buC[a])
    # unaligned titles
    ct, ctf = Counter(), defaultdict(set)
    for fn in glob.glob(f"{out}/ctitles-*.tsv"):
        for line in open(fn, encoding="utf-8"):
            acc, grp, t = line.rstrip("\n").split("\t", 2)
            ct[t] += 1
            ctf[t].add(acc)
    with open(f"{top}/c-unaligned-titles-final.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["title", "sections", "filings", "c4s_topic", "c4p_topic"])
        for t, n in ct.most_common():
            k = c4sing(c4norm(t))
            w.writerow([t, n, len(ctf[t]), TITLE_TOPIC_S.get(k, ""), TITLE_TOPIC_P.get(k, "")])
    # C (previous) for the diff
    rowsC, _, _ = load(f"{top}/out-c/filings-*.csv")
    trC, byRowC = tableRowsOf(rowsC)

    def table(cols, fn):
        L = ["| row | " + " | ".join(h for _, h in cols) + " |", "|---|" + "---:|" * len(cols)]
        for g, rs in tr:
            s = fn(rs)
            vals = [(f"{s[k]:,}" if isinstance(s[k], int) else s[k]) if (g not in UNSCORED or k == "filings")
                    else "–" for k, _ in cols]
            L.append(f"| {g} | " + " | ".join(vals) + " |")
        return L

    L = ["# FINAL: sections vs FASB us-gaap 2026 networks (A, B, C rerun with the three fixes)\n"]
    L.append(f"Same corpus ({len(rows) + len(errors):,} filings, {len(errors)} corrupt zips). Changes from A/B/C "
             "(smScanFinal.py; smScan.py and the A/B/C files are unchanged):\n"
             "1. Title suffixes are parsed broadly: Detail*, Details Textual/Narrative, Narrative and numbered Details "
             "→ Details; Table → Tables; Policy → Policies; Parentheticals → Parenthetical.\n"
             "2. Network ties are broken deterministically: larger overlap, then smaller |N|, then role URI ascending.\n"
             "3. The C statement title route counts only for us-gaap-basis filings. IFRS statements with a title "
             "type are \"type only\": not aligned, and their facts don't count as aligned.\n"
             "4. c4p, reported only: like c4s, against the FASB title up to its first comma.\n")
    nRc = sum(rc.values())
    L.append(f"## 1. Reclassified suffixes ({nRc:,} sections, all filings)\n")
    L.append("| category | suffix | sections |")
    L.append("|---|---|---:|")
    for k, n in rc.most_common(20):
        L.append(f"| {dict(D='Disclosure', S='Statement')[k[0]]} | ({k[2:]}) | {n:,} |")
    if len(rc) > 20:
        L.append(f"| … | {len(rc) - 20} more (suffix-reclass-final.csv) | {sum(n for _, n in rc.most_common()[20:]):,} |")
    L.append(f"\n## 2. Ties\n\nbest_units changed against the C run in {chC:,} filings, and against the first (A/B) "
             f"run in {chA:,}. For reference, the first run and the C run differed from each other in {chAC:,} "
             "filings. Suffixes don't enter scoring, so these differences are tie-breaks only.\n")
    L.append("## 3. Section alignment (C final)\n")
    L += table([("filings", "filings"), ("stmt_aligned", "statements aligned"),
                ("stmt_type_only", "statements type only (IFRS)"), ("paren_aligned", "parenthetical aligned"),
                ("notes_aligned", "Notes aligned"), ("tdp_aligned", "T/D/P aligned"),
                ("tdp_own_strong", "T/D/P own strong"), ("tdp_inherited", "T/D/P inherited"),
                ("tdp_not_aligned", "T/D/P not aligned"), ("disc_aligned", "all disclosures aligned")], statsC)
    L.append("\n## 4. Fact weighting (C final)\n")
    L += table([("filings", "filings"), ("num_in_aligned", "numeric facts in an aligned section"),
                ("custom_num_in_aligned", "custom numeric facts in an aligned section"),
                ("num_in_own_strong", "numeric, own-strong only"),
                ("custom_num_in_own_strong", "custom numeric, own-strong only"),
                ("unaligned_disc", "unaligned disclosure sections"), ("c4_share", "c4"), ("c4s_share", "c4s"),
                ("c4p_share", "c4p")], statsC)
    L.append("\n## 5. Final vs C, 10-K and 10-Q (percentage points)\n")
    keys = [("stmt_aligned", "statements aligned"), ("notes_aligned", "Notes aligned"),
            ("tdp_aligned", "T/D/P aligned"), ("tdp_inherited", "T/D/P inherited"),
            ("disc_aligned", "disclosures aligned"), ("num_in_aligned", "numeric in aligned"),
            ("custom_num_in_aligned", "custom numeric in aligned"), ("custom_num_in_own_strong", "custom numeric own strong")]
    L.append("| row | sections Notes / T/D/P (C → final) | " + " | ".join(h for _, h in keys) + " |")
    L.append("|---|---|" + "---:|" * len(keys))
    pv = lambda x: float(x.rstrip("%")) if x.endswith("%") else None
    for g in ("10-K", "10-Q"):
        a, b = statsC(byRowC[g]), statsC(byRow[g])
        cells = []
        for k, _ in keys:
            x, y = pv(a[k]), pv(b[k])
            cells.append(f"{a[k]} → {b[k]} ({y - x:+.1f})" if x is not None and y is not None else "–")
        L.append(f"| {g} | {a['notes_sections']:,} / {a['tdp_sections']:,} → {b['notes_sections']:,} / "
                 f"{b['tdp_sections']:,} | " + " | ".join(cells) + " |")
    sA = statsAB([r for r in rows if r["group"] in ("10-K", "10-Q")], "")
    sB = statsAB([r for r in rows if r["group"] in ("10-K", "10-Q")], "b_")
    L.append(f"\nA and B on the final parsing, 10-K + 10-Q pooled: Notes strong A {sA['notes_strong']} / B "
             f"{sB['notes_strong']}; disclosures strong A {sA['disc_strong']} / B {sB['disc_strong']}; T/D/P parent "
             f"link exact {sA['td_linked']}, with prefix {sA['td_linked_prefix']}. Full rows are in "
             "aggregate-final-a.csv and aggregate-final-b.csv.\n")
    nU = sum(ct.values())
    L.append(f"## 6. Top 30 titles of disclosure sections still unaligned under final C, 10-K + 10-Q ({nU:,} sections)\n")
    L.append("| # | title | sections | filings | c4s | c4p |")
    L.append("|---:|---|---:|---:|---|---|")
    for i, (t, n) in enumerate(ct.most_common(30), 1):
        k = c4sing(c4norm(t))
        L.append(f"| {i} | {t} | {n:,} | {len(ctf[t]):,} | {TITLE_TOPIC_S.get(k, '')} | {TITLE_TOPIC_P.get(k, '')} |")
    L.append("\nFiles (*-final): per-filing-final.csv (all A/B/C columns + suffix_reclass), sections-sample-final.csv "
             "(adds c4p_topic), aggregate-final-a.csv / -b.csv / -c.csv, suffix-reclass-final.csv, "
             "c-unaligned-titles-final.csv, aggregate-final.md, smScanFinal.py, smAggregateFinal.py, run-final.sh.")
    open(f"{top}/aggregate-final.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


main()
