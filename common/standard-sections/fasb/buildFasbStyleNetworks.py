#!/usr/bin/env python3
"""Build the standard-section (network) concept lists for a FASB-published taxonomy.

Works for the FASB US GAAP taxonomy (us-gaap) and the SEC Reporting Taxonomy (srt),
which share the same package layout:

    <pkg>/elts/<prefix>-roles-<year>.xsd     role definitions ("<sort> - <Category> - <Title>")
    <pkg>/stm/*-pre-<year>.xml, *-def-<year>.xml   statement networks
    <pkg>/dis/*-pre-<year>.xml, *-def-<year>.xml   disclosure networks

Each link role (network) becomes one JSON object:
    role        the role URI
    kind        "statement" or "disclosure"
    definition  the role definition text
    title       the definition without its sort code and category
    topic       the linkbase file group without the taxonomy prefix, e.g. "dis-leas"
                (srt: "dis-srt-..." / "stm-srt-...")
    group       linkbase file groups the role appears in
    concepts    every concept (prefix:localName) the role's presentation or
                definition links point to, sorted

Usage:
    buildFasbStyleNetworks.py us-gaap <path to us-gaap-2026 package dir> fasb-networks-2026.json
    buildFasbStyleNetworks.py srt     <path to srt-2026 package dir>     srt-networks-2026.json

The packages are published at https://xbrl.fasb.org/us-gaap/2026/us-gaap-2026.zip and
https://xbrl.fasb.org/srt/2026/srt-2026.zip. Plain regular expressions are used on purpose:
the FASB linkbases are machine-generated and regular, and this keeps the script dependency-free.
"""
import collections, glob, json, os, re, sys

Q = "['\"]"          # FASB files use single quotes; accept either
NQ = "[^'\"]"


def build(taxonomy, pkg, year):
    pkg = pkg.rstrip("/") + "/"
    rolesXsd = pkg + "elts/%s-roles-%s.xsd" % ("us" if taxonomy == "us-gaap" else taxonomy, year)
    t = open(rolesXsd, encoding="utf-8").read()
    roleDef = {m.group(1): m.group(2).strip()
               for m in re.finditer(r"roleURI=%s(%s+)%s>\s*<link:definition>(.*?)</link:definition>" % (Q, NQ, Q), t, re.S)}

    nets = collections.defaultdict(lambda: {"file": set(), "concepts": set()})
    files = []
    for sub in ("stm", "dis"):
        for lb in ("pre", "def"):
            files += glob.glob(pkg + "%s/*-%s-%s.xml" % (sub, lb, year))
    linkRe = re.compile(r"<link:(presentation|definition)Link [^>]*xlink:role=%s(%s+)%s[^>]*>(.*?)</link:\1Link>" % (Q, NQ, Q), re.S)
    hrefRe = re.compile(r"xlink:href=%s[^'\"#]*#(%s+)%s" % (Q, NQ, Q))
    for f in files:
        x = open(f, encoding="utf-8").read()
        for m in linkRe.finditer(x):
            role = m.group(2)
            for h in hrefRe.findall(m.group(3)):
                p, _, n = h.partition("_")
                nets[role]["concepts"].add(p + ":" + n)
            nets[role]["file"].add(os.path.basename(f).replace("-%s.xml" % year, "").rsplit("-", 1)[0])

    out = []
    for r, v in sorted(nets.items()):
        d = roleDef.get(r, "")
        parts = [p.strip() for p in d.split(" - ", 2)]
        title = parts[2] if len(parts) == 3 else d
        group = sorted(v["file"])
        if taxonomy == "us-gaap":
            kind = r.split("/role/")[1].split("/")[0] if "/role/" in r else "?"
            # key order kept identical to the files used in the census
            out.append({"role": r, "kind": kind, "definition": d, "group": group,
                        "concepts": sorted(v["concepts"]), "title": title,
                        "topic": group[0].replace("us-gaap-", "")})
        else:
            g = group[0]                        # e.g. srt-dis-sec-cndfir
            kind = "statement" if "-stm-" in g else "disclosure"
            topic = ("stm-srt-" if kind == "statement" else "dis-srt-") + g[8:]
            out.append({"role": r, "kind": kind, "definition": d, "title": title,
                        "topic": topic, "group": group, "concepts": sorted(v["concepts"])})
    return out


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("us-gaap", "srt"):
        sys.exit(__doc__)
    taxonomy, pkg, outFile = sys.argv[1:]
    year = re.search(r"(20\d\d)", os.path.basename(pkg.rstrip("/")) or pkg).group(1)
    out = build(taxonomy, pkg, year)
    json.dump(out, open(outFile, "w"), indent=0)
    print(outFile, len(out), "networks", dict(collections.Counter(o["kind"] for o in out)),
          "missing definitions", sum(not o["definition"] for o in out))


if __name__ == "__main__":
    main()
