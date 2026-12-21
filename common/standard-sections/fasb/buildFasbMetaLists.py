#!/usr/bin/env python3
"""Extract the concept lists used for "FASB meta coverage" from the us-gaap 2026 meta module.

    trait.txt          targets of trait-concept arcs (concepts that have a FASB trait)
    classSubclass.txt  sources and targets of class-subclass arcs
    dimEquiv.txt       sources of concept-dimensional-equivalent arcs

One prefix:localName per line, sorted. The census matches us-gaap facts to these by local name.

Usage: buildFasbMetaLists.py <us-gaap-2026 package dir> <output dir>
"""
import collections, os, re, sys

SPEC = {"trait": ("us-gaap-traitConcept-2026.xsd", ("to",)),
        "classSubclass": ("us-gaap-classSubclass-2026.xsd", ("from", "to")),
        "dimEquiv": ("us-gaap-conceptDimensionalEquivalent-2026.xsd", ("from",))}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    D = os.path.join(sys.argv[1], "meta") + "/"
    os.makedirs(sys.argv[2], exist_ok=True)
    for k, (f, ends) in SPEC.items():
        t = open(D + f, encoding="utf-8").read()
        locs = {m.group(2): m.group(1) for m in re.finditer(r"xlink:href='[^'#]*#([^']+)' xlink:label='([^']+)'", t)}
        names = set()
        for m in re.finditer(r"<link:definitionArc [^>]*>", t):
            a = m.group(0)
            for e in ends:
                lab = re.search(r"xlink:%s='([^']+)'" % e, a).group(1)
                p, _, n = locs[lab].partition("_")
                names.add(p + ":" + n)
        open(os.path.join(sys.argv[2], k + ".txt"), "w").write("\n".join(sorted(names)) + "\n")
        print(k, len(names), dict(collections.Counter(n.split(":")[0] for n in names)))


if __name__ == "__main__":
    main()
