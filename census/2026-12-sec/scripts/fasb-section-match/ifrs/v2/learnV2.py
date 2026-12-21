#!/usr/bin/env python3
"""ifrs-v2 step 2-3: learn topics for the 87 catalog-only IFRS text blocks from the filings (learn half), and measure
agreement on the evaluate half.

  learnV2.py out-dump

Learn half = sha1(accession) even (split 0), evaluate half = odd (split 1).
For each Notes section holding one of the 87 text blocks, its Tables/Details/Policies children (parent by exact title
or title + " - ...") that are own-strong in variant B vote with their best unit (B already excludes dis-ifrs800500).
Learned topic = top unit if it has >= 10 child sections, from >= 5 filings, and >= 50% of the votes; else unmapped.
Writes learned-table-ifrs-v2.csv, learned-map.json, agreement-ifrs-v2.json.
"""
import csv, glob, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
IFRS = os.path.dirname(HERE)
MIN_N, MIN_FILINGS, MIN_SHARE = 10, 5, 0.5


def main():
    out = sys.argv[1]
    cat = json.load(open(f"{IFRS}/catalog-textblocks-2025.json"))
    targets = {c.split(":", 1)[1] for c in cat["unmapped_catalog_textblocks"]}
    stem = {k.split(":", 1)[1]: v for k, v in cat["stem_strong"].items()}
    titles = defaultdict(list)
    for e in json.load(open(f"{IFRS}/ifrs-networks-2025.json")):
        titles[e["topic"]].append(e["title"])
    label = lambda u: min(titles.get(u, [u]), key=len) if u else ""

    byAcc = defaultdict(list)
    for fn in glob.glob(f"{HERE}/{out}/sections-*.csv"):
        for r in csv.DictReader(open(fn, newline="", encoding="utf-8")):
            byAcc[r["accession"]].append(r)
    # votes[split][tb] -> Counter(unit), filings[split][tb][unit] -> set(acc), notes[split][tb] -> number of Notes sections
    votes = {0: defaultdict(Counter), 1: defaultdict(Counter)}
    fil = {0: defaultdict(lambda: defaultdict(set)), 1: defaultdict(lambda: defaultdict(set))}
    notes = {0: Counter(), 1: Counter()}
    noteChildren = {0: [], 1: []}  # (tbs, [child units]) per Notes section, for the evaluate-half agreement
    for acc, secs in byAcc.items():
        split = int(secs[0]["split"])
        kids = defaultdict(list)
        for r in secs:
            if r["category"] == "Disclosure" and r["subtype"] != "Notes" and r["b_grade"] == "strong":
                p = r["parent"] or r["parent_prefix"]
                if p:
                    kids[p].append(r["b_best_unit"])
        for r in secs:
            if r["category"] != "Disclosure" or r["subtype"] != "Notes":
                continue
            tbs = sorted(set(filter(None, r["tb_names"].split("|"))) & targets)
            if not tbs:
                continue
            units = kids.get(r["nt"], [])
            noteChildren[split].append((tbs, units, acc))
            for tb in tbs:
                notes[split][tb] += 1
                for u in units:
                    votes[split][tb][u] += 1
                    fil[split][tb][u].add(acc)
    learned, rows = {}, []
    for tb in sorted(targets):
        v = votes[0][tb]
        n = sum(v.values())
        top = v.most_common(3)
        topic, why = "", ""
        if top:
            u, c = top[0]
            nf = len(fil[0][tb][u])
            if c >= MIN_N and nf >= MIN_FILINGS and c / n >= MIN_SHARE:
                topic = u
            else:
                why = (f"top {c} children" if c < MIN_N else "") + (f" {nf} filings" if nf < MIN_FILINGS else "") + \
                      (f" share {c / n:.0%}" if c / n < MIN_SHARE else "")
        else:
            why = "no own-strong children"
        if topic:
            learned[tb] = topic
        runner = ""
        if topic in ("dis-ifrs800100", "dis-ifrs800200") and len(top) > 1:
            runner = f"{top[1][0]} {top[1][1] / n:.0%}"
        allFil = set().union(*fil[0][tb].values()) if fil[0][tb] else set()
        rows.append({"text_block": tb, "notes_sections_learn": notes[0][tb], "children": n, "filings": len(allFil),
                     "top3": "; ".join(f"{u} {c / n:.0%} ({c})" for u, c in top),
                     "learned_topic": topic, "learned_label": label(topic), "runner_up_if_800100_800200": runner,
                     "unmapped_reason": why.strip(), "stem_strong": stem.get(tb, ""),
                     "agree_with_stem": ("yes" if stem.get(tb) == topic else "no") if (stem.get(tb) and topic) else "",
                     "notes_sections_eval": notes[1][tb]})
    with open(f"{HERE}/learned-table-ifrs-v2.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    json.dump({f"ifrs-full:{k}": v for k, v in sorted(learned.items())}, open(f"{HERE}/learned-map.json", "w"), indent=1)
    # evaluate half: does the learned topic match the own-strong units of the note's children?
    agreeKids = totKids = notesWithKids = notesMajority = notesCovered = 0
    for tbs, units, acc in noteChildren[1]:
        lt = {learned[t] for t in tbs if t in learned}
        if not lt:
            continue
        notesCovered += 1
        if not units:
            continue
        notesWithKids += 1
        a = sum(1 for u in units if u in lt)
        agreeKids += a
        totKids += len(units)
        top = Counter(units).most_common(1)[0][0]
        notesMajority += top in lt
    learnAgree = sum(1 for tbs, units, acc in noteChildren[0] for u in units
                     if u in {learned[t] for t in tbs if t in learned})
    learnTot = sum(len(units) for tbs, units, acc in noteChildren[0] if any(t in learned for t in tbs))
    ag = {"eval_notes_with_learned_tb": notesCovered, "eval_notes_with_strong_children": notesWithKids,
          "eval_child_agreement": agreeKids / totKids if totKids else None, "eval_children": totKids,
          "eval_note_majority_agreement": notesMajority / notesWithKids if notesWithKids else None,
          "learn_child_agreement_in_sample": learnAgree / learnTot if learnTot else None, "learn_children": learnTot,
          "learned": len(learned), "targets": len(targets),
          "stem_overlap": sum(1 for r in rows if r["agree_with_stem"]),
          "stem_agree": sum(1 for r in rows if r["agree_with_stem"] == "yes")}
    json.dump(ag, open(f"{HERE}/agreement-ifrs-v2.json", "w"), indent=1)
    print(json.dumps(ag, indent=1))
    for r in rows:
        if r["children"] or r["notes_sections_learn"]:
            print(f"{r['text_block'][12:-11]:<60} n={r['children']:<5} f={r['filings']:<4} {r['learned_topic']:<16} "
                  f"stem={r['stem_strong']:<16} {r['agree_with_stem']:<3} | {r['top3'][:80]} {r['unmapped_reason']}")


main()
