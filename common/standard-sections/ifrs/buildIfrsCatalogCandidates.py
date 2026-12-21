#!/usr/bin/env python3
"""List the IFRS catalog text blocks that buildIfrsNetworks.py could not map, with name-stem candidates.

For each text block in the [800500] "List of notes" catalog that no disclosure network holds,
the disclosure networks are ranked by how many of their line-item names contain the text
block's stem (DisclosureOf<stem>Explanatory), falling back to all-token containment.
This evidence proved too weak to use directly; the census learned the mapping from filings
instead (results/section-match/ifrs-v2). It is kept as a cross-check ("stem_strong").

Output JSON: {"unmapped_catalog_textblocks": [...], "stem_strong": {tb: topic}, "stem_top3": {tb: [[score, topic], ...]}}

Usage: buildIfrsCatalogCandidates.py ifrs-networks-2025.json catalog-textblocks-2025.json
"""
import json, re, sys

STOP = ("And", "Of", "Other", "The", "In", "For", "To", "On")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    nets = json.load(open(sys.argv[1]))
    cat = [o for o in nets if o.get("catalog")][0]
    mapped = set()
    for o in nets:
        if not o.get("catalog"):
            mapped |= {c for c in o["concepts"] if c.endswith("Explanatory")}
    unmapped = [c for c in cat["concepts"] if c.endswith("Explanatory") and c not in mapped]
    cands = [o for o in nets if o["kind"] == "disclosure" and not o.get("catalog")]

    def stem(c):
        n = re.sub(r"^DisclosureOf", "", c.split(":")[1])
        return re.sub(r"Explanatory$", "", n)

    def score(o, s):
        return sum(s in c.split(":")[1] for c in o["concepts"] if not c.endswith("Explanatory"))

    res = {}
    for c in unmapped:
        s = stem(c)
        sc = sorted(((score(o, s), o["topic"]) for o in cands), reverse=True)
        if sc[0][0] == 0:
            toks = [t for t in re.findall(r"[A-Z][a-z]+|[A-Z]+(?![a-z])", s) if t not in STOP]

            def s2(o):
                return sum(all(t in c2.split(":")[1] for t in toks) for c2 in o["concepts"] if not c2.endswith("Explanatory"))
            sc = sorted(((s2(o), o["topic"]) for o in cands), reverse=True)
        res[c] = [list(x) for x in sc[:3]]
    strong = {}
    for c, sc in res.items():
        (s1, t1), (s2_, _) = sc[0], sc[1]
        if s1 >= 5 and s1 >= 2 * max(s2_, 1):
            strong[c] = t1
    json.dump({"unmapped_catalog_textblocks": sorted(res), "stem_strong": strong, "stem_top3": res},
              open(sys.argv[2], "w"), indent=0)
    print(sys.argv[2], len(res), "unmapped catalog text blocks,", len(strong), "with a strong stem match")


if __name__ == "__main__":
    main()
