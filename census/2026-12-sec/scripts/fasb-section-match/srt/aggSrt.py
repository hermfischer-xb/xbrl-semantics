#!/usr/bin/env python3
"""SRT pass aggregation: final -> S0 -> S1 for the us-gaap rows, v2 -> v2+SRT for the IFRS rows. Writes *-srt files here.

  aggSrt.py

Reads ../out-final (final), out-S0, out-S1, ../ifrs/v2/out-learned (v2) and out-ifrs-srt.
"""
import csv, glob, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
_src = open(os.path.join(PARENT, "smAggregateFinal.py")).read()
_ns = {"__file__": os.path.join(PARENT, "smAggregateFinal.py"), "__name__": "lib"}
exec(compile(_src[: _src.rindex("\nmain()")], "smAggregateFinal.py", "exec"), _ns)
statsC, pct = _ns["statsC"], _ns["pct"]
STRCOLS = {"best_units", "suffix_reclass", "c_srt_units", "ifrs_years", "secs", "error"}
UNSCORED = {"N-CSR/N-CSRS", "485BPOS/497", "fee exhibits (EX-FILING FEES)", "SD"}
USROWS = ["10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "40-F", "6-K", "8-K", "S-1/F-1", "other"]
KEYS = [("stmt_aligned", "statements"), ("notes_aligned", "Notes"), ("tdp_aligned", "T/D/P"),
        ("disc_aligned", "disclosures"), ("num_in_aligned", "numeric facts"), ("custom_num_in_aligned", "custom numeric")]
WATCH = [("schedule ii - valuation and qualifying accounts", lambda t: t == "schedule ii - valuation and qualifying accounts"),
         ("…valuation and qualifying accounts… (any title containing)", lambda t: "valuation and qualifying accounts" in t),
         ("…condensed financial information… / …parent company… (any)",
          lambda t: "condensed financial information" in t or "parent company" in t),
         ("…real estate and accumulated depreciation… (any)", lambda t: "real estate and accumulated depreciation" in t)]


def load(d):
    rows, cols = [], None
    for fn in sorted(glob.glob(f"{d}/filings-*.csv")):
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            cols = cols or list(r.keys())
            if r["error"]:
                continue
            for k in cols[7:]:
                if k not in STRCOLS:
                    r[k] = int(r[k] or 0)
            rows.append(r)
    return rows, cols


def usRows(rows):
    us = [r for r in rows if r["basis"] == "us-gaap" and r["group"] not in UNSCORED]
    by = defaultdict(list)
    for r in us:
        by[r["group"]].append(r)
    name = lambda g: f"{g} us-gaap" if g in ("20-F", "40-F", "6-K") else g
    return [(name(g), by[g]) for g in USROWS if by[g]] + [("all us-gaap scored", us)]


def ifrsRows(rows):
    by = defaultdict(list)
    for r in rows:
        if r["basis"] == "ifrs":
            by[r["group"] if r["group"] in ("20-F", "40-F", "6-K") else "other"].append(r)
    return [(f"{g} ifrs", by[g]) for g in ("20-F", "40-F", "6-K", "other")] + \
           [("all ifrs", [r for r in rows if r["basis"] == "ifrs"])]


def titles(d):
    ct, ctf = Counter(), defaultdict(set)
    for fn in glob.glob(f"{d}/ctitles-*.tsv"):
        for line in open(fn, encoding="utf-8"):
            acc, grp, t = line.rstrip("\n").split("\t", 2)
            if grp in ("10-K", "10-Q"):
                ct[t] += 1
                ctf[t].add(acc)
    return ct, ctf


def srtUnits(rows):
    c = Counter()
    for r in rows:
        for part in filter(None, r.get("c_srt_units", "").split(";")):
            u, n = part.rsplit(":", 1)
            c[u] += int(n)
    return c


def main():
    runs = {"final": load(f"{PARENT}/out-final")[0], "S0": load(f"{HERE}/out-S0")[0], "S1": load(f"{HERE}/out-S1")[0]}
    for v in ("S0", "S1"):
        rows, cols = load(f"{HERE}/out-{v}")
        with open(f"{HERE}/per-filing-{v}-srt.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(sorted(rows, key=lambda r: (r["filingDate"], r["accession"])))
    iv2 = load(f"{PARENT}/ifrs/v2/out-learned")[0]
    isrt, icols = load(f"{HERE}/out-ifrs-srt")
    with open(f"{HERE}/per-filing-ifrs-srt.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=icols)
        w.writeheader()
        w.writerows(sorted(isrt, key=lambda r: (r["filingDate"], r["accession"])))
    tr = {k: usRows(v) for k, v in runs.items()}
    itr = {"v2": ifrsRows(iv2), "v2+SRT": ifrsRows(isrt)}
    with open(f"{HERE}/aggregate-srt.csv", "w", newline="", encoding="utf-8") as fh:
        w = None
        for name, t in list(tr.items()) + list(itr.items()):
            for g, rs in t:
                s = statsC(rs)
                s["srt_aligned_sections"] = sum(r.get("c_srt_aligned", 0) for r in rs)
                if w is None:
                    w = csv.writer(fh)
                    w.writerow(["run", "row"] + list(s))
                w.writerow([name, g] + list(s.values()))
    tt = {k: titles(d) for k, d in (("final", f"{PARENT}/out-final"), ("S0", f"{HERE}/out-S0"), ("S1", f"{HERE}/out-S1"))}
    with open(f"{HERE}/c-unaligned-titles-srt.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["title", "sections_final", "sections_S0", "sections_S1", "filings_S1"])
        for t, n in tt["S1"][0].most_common():
            w.writerow([t, tt["final"][0][t], tt["S0"][0][t], n, len(tt["S1"][1][t])])

    L = ["# SRT pass: srt-aware matching and the 46 SRT networks\n"]
    L.append("Final C, with matching on prefix:local for us-gaap and srt (both by local name across years): S_std = the "
             "section's us-gaap + srt items, network names = their us-gaap: + srt: concepts (Abstract/Axis/Member/Domain/"
             "Table/LineItems dropped). Text blocks are us-gaap and srt *TextBlock. S0 = FASB networks only; S1 = FASB + "
             "the 46 SRT networks (stm-srt-com maps to no unit). Otherwise as final: broad suffixes, deterministic ties, "
             "the us-gaap-only title route. Before launch, smScanSrt.py with the us-gaap-only key reproduced final exactly "
             "on a 60-filing check, and smScanIfrsSrt.py with IFRS networks only reproduced v2 on 31 IFRS filings.\n")
    L.append("## us-gaap rows: final → S0 → S1\n")
    L.append("| row | filings | " + " | ".join(h for _, h in KEYS) + " | dis-srt aligned sections (S1) |")
    L.append("|---|---:|" + "---|" * len(KEYS) + "---:|")
    for i, (g, rs) in enumerate(tr["final"]):
        ss = [statsC(tr[v][i][1]) for v in ("final", "S0", "S1")]
        L.append(f"| {g} | {len(rs):,} | " + " | ".join(" → ".join(s[k] for s in ss) for k, _ in KEYS) +
                 f" | {sum(r.get('c_srt_aligned', 0) for r in tr['S1'][i][1]):,} |")
    su = srtUnits(runs["S1"])
    L.append(f"\nTop dis-srt units among C-aligned sections in S1 (all rows; {sum(su.values()):,} sections): " +
             ", ".join(f"{u} {n:,}" for u, n in su.most_common(14)) + "\n")
    # twin ties: SRT networks duplicate FASB dis-sec-* / dis-ei / dis-equity networks that already list the same srt concepts
    def sums(rows):
        c = Counter()
        for r in rows:
            if r["basis"] == "us-gaap":
                for k in ("b_stmt_strong", "b_disc_strong", "b_sched_strong", "c_tdp_own", "c_disc_aligned",
                          "c_num_in_own", "c_custom_num_in_own"):
                    c[k] += r.get(k, 0)
        return c
    sm = {v: sums(runs[v]) for v in ("final", "S0", "S1")}
    L.append("Why S1 adds nothing for us-gaap filers: every SRT network has a FASB twin that already lists the same srt "
             "concepts (dis-sec-cndfir, dis-sec-vq, dis-sec-re, dis-sec-mort, dis-ei, dis-equity …). Once srt items are "
             "in the key, a section matching the SRT network ties with its twin. In the S1 5% sample, 857 of the 858 "
             "sections whose best unit is dis-srt-* have margin 1.0, so they are never strong. Their C unit comes from "
             "the twin (the text-block topic sorts first, or by parent). Strong grades that the twin earned in S0 are "
             "lost to the tie:\n")
    L.append("| us-gaap basis, all rows | final | S0 | S1 | S1 − S0 |")
    L.append("|---|---:|---:|---:|---:|")
    for k, h in (("b_stmt_strong", "statement sections strong (B)"), ("b_disc_strong", "disclosure sections strong (B)"),
                 ("b_sched_strong", "schedule sections strong (B)"), ("c_tdp_own", "T/D/P own strong (C)"),
                 ("c_disc_aligned", "disclosure sections aligned (C)"), ("c_num_in_own", "numeric facts, own-strong"),
                 ("c_custom_num_in_own", "custom numeric facts, own-strong")):
        L.append(f"| {h} | {sm['final'][k]:,} | {sm['S0'][k]:,} | {sm['S1'][k]:,} | {sm['S1'][k] - sm['S0'][k]:+,} |")
    L.append("\nThe S0 gain comes from srt items and srt text blocks in the FASB networks themselves. Schedule II Notes "
             "align via srt:…ValuationAndQualifyingAccountsDisclosureTextBlock in dis-sec-vq, and real-estate Schedule "
             "III via dis-sec-re. Schedule I (condensed parent) stays mostly unaligned in both variants: its sections are "
             "parent-only statements whose items match the statement networks, not dis-sec-cndfir.\n")
    L.append("## Watched unaligned titles, 10-K + 10-Q (sections)\n")
    L.append("| title | final | S0 | S1 |")
    L.append("|---|---:|---:|---:|")
    for label, f in WATCH:
        L.append(f"| {label} | " + " | ".join(f"{sum(n for t, n in tt[v][0].items() if f(t)):,}" for v in ("final", "S0", "S1"))
                 + " |")
    L.append(f"\n## Top 30 unaligned disclosure titles under S1, 10-K + 10-Q ({sum(tt['S1'][0].values()):,} sections; "
             f"final {sum(tt['final'][0].values()):,}, S0 {sum(tt['S0'][0].values()):,})\n")
    L.append("| # | title | sections S1 | filings | final |")
    L.append("|---:|---|---:|---:|---:|")
    for i, (t, n) in enumerate(tt["S1"][0].most_common(30), 1):
        L.append(f"| {i} | {t} | {n:,} | {len(tt['S1'][1][t]):,} | {tt['final'][0][t]:,} |")
    L.append("\n## IFRS rows: v2 → v2 + SRT networks (srt-aware key)\n")
    L.append("| row | filings | " + " | ".join(h for _, h in KEYS) + " | dis-srt aligned sections |")
    L.append("|---|---:|" + "---|" * len(KEYS) + "---:|")
    for i, (g, rs) in enumerate(itr["v2"]):
        ss = [statsC(itr[v][i][1]) for v in ("v2", "v2+SRT")]
        L.append(f"| {g} | {len(rs):,} | " + " | ".join(" → ".join(s[k] for s in ss) for k, _ in KEYS) +
                 f" | {sum(r.get('c_srt_aligned', 0) for r in itr['v2+SRT'][i][1]):,} |")
    iu = srtUnits(isrt)
    L.append(f"\nTop dis-srt units, IFRS: " + (", ".join(f"{u} {n:,}" for u, n in iu.most_common(10)) or "none") + "\n")
    L.append("Files (srt/): aggregate-srt.csv (final / S0 / S1 / v2 / v2+SRT, all columns + srt_aligned_sections), "
             "per-filing-S0-srt.csv, per-filing-S1-srt.csv, per-filing-ifrs-srt.csv, c-unaligned-titles-srt.csv "
             "(final / S0 / S1 counts), aggregate-srt.md, ifrs-srt-networks.json, run-srt.sh, run-ifrs-srt.sh, aggSrt.py; "
             "../smScanSrt.py, ../smScanIfrsSrt.py.")
    open(f"{HERE}/aggregate-srt.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


main()
