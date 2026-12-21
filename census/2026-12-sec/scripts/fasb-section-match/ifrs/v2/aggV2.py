#!/usr/bin/env python3
"""ifrs-v2 steps 4-5: like-for-like evaluation on the odd half and full-corpus v2 rows.

  aggV2.py            (reads ../per-filing-ifrs.csv for v1, out-learned/ for v2, learned-table-ifrs-v2.csv)

Writes per-filing-ifrs-v2.csv, aggregate-ifrs-v2.csv, c-unaligned-titles-ifrs-v2.csv, aggregate-ifrs-v2.md.
"""
import csv, glob, hashlib, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
IFRS = os.path.dirname(HERE)
PARENT = os.path.dirname(IFRS)
_src = open(os.path.join(PARENT, "smAggregateFinal.py")).read()
_ns = {"__file__": os.path.join(PARENT, "smAggregateFinal.py"), "__name__": "lib"}
exec(compile(_src[: _src.rindex("\nmain()")], "smAggregateFinal.py", "exec"), _ns)
statsC, pct = _ns["statsC"], _ns["pct"]
STRCOLS = {"best_units", "suffix_reclass", "ifrs_years", "secs", "error"}
FORMS = ("20-F", "40-F", "6-K")


def load(paths):
    rows, cols = [], None
    for fn in paths:
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            cols = cols or list(r.keys())
            if r["error"]:
                continue
            for k in cols[7:]:
                if k not in STRCOLS:
                    r[k] = int(r[k] or 0)
            rows.append(r)
    return rows, cols


odd = lambda a: int(hashlib.sha1(a.encode()).hexdigest(), 16) % 2 == 1


def groups(rows):
    by = defaultdict(list)
    for r in rows:
        if r["basis"] != "ifrs":
            continue
        by[r["group"] if r["group"] in FORMS else "other"].append(r)
    return [(f"{g} ifrs", by[g]) for g in FORMS + ("other",)] + [("all ifrs", [r for r in rows if r["basis"] == "ifrs"])]


def main():
    v1, _ = load([f"{IFRS}/per-filing-ifrs.csv"])
    v2, cols = load(sorted(glob.glob(f"{HERE}/out-learned/filings-*.csv")))
    v2.sort(key=lambda r: (r["filingDate"], r["accession"]))
    with open(f"{HERE}/per-filing-ifrs-v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(v2)
    sets = {"v1 all": groups(v1), "v1 odd": groups([r for r in v1 if odd(r["accession"])]),
            "v2 odd": groups([r for r in v2 if odd(r["accession"])]), "v2 all": groups(v2)}
    keys = [("notes_aligned", "Notes aligned"), ("tdp_aligned", "T/D/P aligned"), ("tdp_inherited", "T/D/P inherited"),
            ("disc_aligned", "disclosures aligned"), ("num_in_aligned", "numeric in aligned"),
            ("custom_num_in_aligned", "custom numeric in aligned")]
    with open(f"{HERE}/aggregate-ifrs-v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = None
        for name, tr in sets.items():
            for g, rs in tr:
                s = statsC(rs)
                if w is None:
                    w = csv.writer(fh)
                    w.writerow(["set", "row"] + list(s))
                w.writerow([name, g] + list(s.values()))
    # unaligned titles, v2 all
    ct, ctf = Counter(), defaultdict(set)
    for fn in glob.glob(f"{HERE}/out-learned/ctitles-*.tsv"):
        for line in open(fn, encoding="utf-8"):
            acc, grp, t = line.rstrip("\n").split("\t", 2)
            ct[t] += 1
            ctf[t].add(acc)
    with open(f"{HERE}/c-unaligned-titles-ifrs-v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["title", "sections", "filings"])
        for t, n in ct.most_common():
            w.writerow([t, n, len(ctf[t])])
    ag = json.load(open(f"{HERE}/agreement-ifrs-v2.json"))
    lt = list(csv.DictReader(open(f"{HERE}/learned-table-ifrs-v2.csv", newline="", encoding="utf-8")))
    fasb, _ = load([f"{PARENT}/per-filing-final.csv"])
    cmp = [(f"{g} us-gaap (FASB final)", [r for r in fasb if r["basis"] == "us-gaap" and r["group"] == g]) for g in FORMS]

    L = ["# ifrs-v2: learned topics for catalog-only IFRS text blocks\n"]
    L.append(f"Learn half = sha1(accession) even ({sum(1 for r in v2 if not odd(r['accession'])):,} IFRS filings); "
             f"evaluate half = odd ({sum(1 for r in v2 if odd(r['accession'])):,}). For each Notes section holding one of "
             "the 87 catalog-only text blocks, its own-strong (variant B) Tables/Details/Policies children (exact or "
             "prefix parent link) vote with their best unit. dis-ifrs800500 is excluded via B. Learned topic = the top "
             "unit with ≥ 10 child sections, from ≥ 5 filings, and ≥ 50% of the votes.\n")
    L.append(f"## Learned mapping\n\n{ag['learned']} of {ag['targets']} text blocks learned. Of the 25 stem_strong "
             f"mappings, {ag['stem_overlap']} also got a learned topic, and {ag['stem_agree']} of those agree.\n")
    L.append(f"Agreement of the learned topic with the own-strong child units of each note:\n"
             f"- evaluate half (out of sample): {ag['eval_child_agreement']:.1%} of {ag['eval_children']:,} child "
             f"sections; the note's majority child unit equals the learned topic in "
             f"{ag['eval_note_majority_agreement']:.1%} of {ag['eval_notes_with_strong_children']:,} notes.\n"
             f"- learn half (in sample): {ag['learn_child_agreement_in_sample']:.1%} of {ag['learn_children']:,}.\n"
             f"{ag['eval_notes_with_learned_tb']:,} evaluate-half Notes sections carry a learned text block.\n")
    L.append("| text block (DisclosureOf…Explanatory) | children | filings | top 3 units (learn half) | learned | "
             "runner-up if 800100/800200 | stem_strong | agree |")
    L.append("|---|---:|---:|---|---|---|---|---|")
    for r in sorted(lt, key=lambda r: -int(r["children"])):
        if not r["learned_topic"]:
            continue
        L.append(f"| {r['text_block'][12:-11]} | {r['children']} | {r['filings']} | {r['top3']} | {r['learned_topic']} | "
                 f"{r['runner_up_if_800100_800200']} | {r['stem_strong']} | {r['agree_with_stem']} |")
    un = [r for r in lt if not r["learned_topic"]]
    L.append(f"\nUnmapped ({len(un)}): " + "; ".join(
        f"{r['text_block'][12:-11]} ({r['unmapped_reason']}{', stem ' + r['stem_strong'] if r['stem_strong'] else ''})"
        for r in sorted(un, key=lambda r: -int(r["children"]))) + "\n")
    L.append("## Like-for-like gain (odd half)\n")
    L.append("| row | set | filings | " + " | ".join(h for _, h in keys) + " |")
    L.append("|---|---|---:|" + "---:|" * len(keys))
    for i, (g, _) in enumerate(sets["v1 all"]):
        for name in ("v1 all", "v1 odd", "v2 odd"):
            rs = sets[name][i][1]
            s = statsC(rs)
            L.append(f"| {g} | {name} | {len(rs):,} | " + " | ".join(s[k] for k, _ in keys) + " |")
    L.append("\n## Full corpus, v2 (learned mapping applied to all IFRS filings)\n")
    full = sets["v2 all"] + cmp
    c1 = [("filings", "filings"), ("stmt_aligned", "statements aligned"), ("paren_aligned", "parenthetical aligned"),
          ("notes_aligned", "Notes aligned"), ("notes_by_tb", "Notes by text block"), ("tdp_aligned", "T/D/P aligned"),
          ("tdp_own_strong", "T/D/P own strong"), ("tdp_inherited", "T/D/P inherited"),
          ("tdp_not_aligned", "T/D/P not aligned"), ("disc_aligned", "all disclosures aligned")]
    c2 = [("num_in_aligned", "numeric facts in an aligned section"),
          ("custom_num_in_aligned", "custom numeric facts in an aligned section"),
          ("num_in_own_strong", "numeric, own-strong only"), ("custom_num_in_own_strong", "custom numeric, own-strong only"),
          ("unaligned_disc", "unaligned disclosure sections")]
    for cs in (c1, c2):
        L.append("| row | " + " | ".join(h for _, h in cs) + " |")
        L.append("|---|" + "---:|" * len(cs))
        for g, rs in full:
            s = statsC(rs)
            L.append(f"| {g} | " + " | ".join(f"{s[k]:,}" if isinstance(s[k], int) else s[k] for k, _ in cs) + " |")
        L.append("")
    L.append(f"## Top 30 unaligned disclosure titles, v2, all IFRS ({sum(ct.values()):,} sections)\n")
    L.append("| # | title | sections | filings |")
    L.append("|---:|---|---:|---:|")
    for i, (t, n) in enumerate(ct.most_common(30), 1):
        L.append(f"| {i} | {t} | {n:,} | {len(ctf[t]):,} |")
    L.append("\nFiles (ifrs/v2/): learned-table-ifrs-v2.csv (all 87), learned-map.json, agreement-ifrs-v2.json, "
             "aggregate-ifrs-v2.csv (v1 all / v1 odd / v2 odd / v2 all, all columns), per-filing-ifrs-v2.csv, "
             "c-unaligned-titles-ifrs-v2.csv, aggregate-ifrs-v2.md; out-dump/ (v1 rescan with every section dumped; "
             "reproduces per-filing-ifrs.csv exactly), out-learned/; learnV2.py, aggV2.py, run-v2.sh; "
             "../../smScanIfrsV2.py.")
    open(f"{HERE}/aggregate-ifrs-v2.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


main()
