#!/usr/bin/env python3
"""Build the standard-section (network) concept lists for the IFRS Accounting Taxonomy.

Input: the full_ifrs folder of the IFRS Accounting Taxonomy 2025 (IFRSAT-2025), as published
by the IFRS Foundation (https://www.ifrs.org/issued-standards/ifrs-taxonomy/).

One JSON object per numbered role ([2xxxxx]-[6xxxxx] statements, [1xxxxx] and [8xxxxx]
disclosures; role groups that differ only by method, e.g. [210000]/[220000], stay separate):
    role, kind, definition, title, topic ("stm-sfp-ifrs210000", "dis-ifrs822390", ...),
    group (linkbase folders), concepts, injectedTextBlocks, catalog (true on [800500])

Why text blocks are injected: unlike FASB, IFRS note networks do not contain their note's
text block. All "Disclosure of ... [text block]" concepts sit in the [800500] "List of notes"
catalog (and policies in [800610]). Each text block is therefore mapped to the disclosure
networks of the IFRS standard that references it (ref_*.xml in the standard's linkbase
folder), preferring a specific standard over IAS 1. Then:
  1. text blocks mapped to more than 3 topics are removed again (too unspecific);
  2. [800610] (accounting policies) is kept as a topic in its own right, not a catalog;
  3. [890000] (IFRS 19) keeps only text blocks that no other topic has.
The 87 text blocks referenced only by IAS 1 stay unmapped here; see
buildIfrsCatalogCandidates.py and the learned mapping in results/section-match/ifrs-v2.

Usage: buildIfrsNetworks.py <IFRSAT-2025/full_ifrs dir> ifrs-networks-2025.json
"""
import collections, glob, json, os, re, sys

STATEMENT_PREFIX = {"2": "stm-sfp", "3": "stm-soi", "4": "stm-soc", "5": "stm-scf", "6": "stm-sheci"}
CATALOG = {"dis-ifrs800500", "dis-ifrs800610"}


def build(D):
    D = D.rstrip("/") + "/"
    defs = {}
    for x in glob.glob(D + "linkbases/*/rol_*.xsd"):
        for m in re.finditer(r'roleURI="([^"]+)">\s*<link:definition>(.*?)</link:definition>', open(x, encoding="utf-8").read(), re.S):
            defs[m.group(1)] = m.group(2).strip()
    nets = collections.defaultdict(lambda: {"roles": set(), "concepts": set(), "files": set()})
    for f in glob.glob(D + "linkbases/*/pre_*.xml") + glob.glob(D + "linkbases/*/def_*.xml"):
        t = open(f, encoding="utf-8").read()
        for m in re.finditer(r'<link:(presentation|definition)Link [^>]*xlink:role="([^"]+)"[^>]*>(.*?)</link:\1Link>', t, re.S):
            num = re.search(r"role-(\d{6})", m.group(2))
            if not num:
                continue
            n = num.group(1)
            for h in re.findall(r'xlink:href="[^"#]*#([^"]+)"', m.group(3)):
                p, _, nm = h.partition("_")
                nets[n]["concepts"].add(p + ":" + nm)
            nets[n]["roles"].add(m.group(2))
            nets[n]["files"].add(os.path.basename(os.path.dirname(f)))
    out = []
    for n, v in sorted(nets.items()):
        role = sorted(v["roles"])[0]
        d = defs.get(role, "")
        if n[0] in STATEMENT_PREFIX:
            kind, topic = "statement", "%s-ifrs%s" % (STATEMENT_PREFIX[n[0]], n)
        elif n[0] in "18":
            kind, topic = "disclosure", "dis-ifrs%s" % n
        else:
            continue
        o = {"role": role, "kind": kind, "definition": d, "title": re.sub(r"^\[\d+\]\s*", "", d),
             "topic": topic, "group": sorted(v["files"]), "concepts": sorted(v["concepts"])}
        if topic in CATALOG:
            o["catalog"] = True
        out.append(o)

    # text block -> topics of the standard(s) that reference it
    cor = open(glob.glob(D + "full_ifrs-cor_*.xsd")[0], encoding="utf-8").read()
    textBlocks = {m.group(1) for m in re.finditer(r'<xsd:element[^>]*name="([^"]+)"[^>]*type="dtr-[0-9]+:textBlockItemType"', cor)}
    byFolder = collections.defaultdict(list)
    for o in out:
        if o["kind"] == "disclosure" and not o.get("catalog"):
            for g in o["group"]:
                byFolder[g].append(o["topic"])
    refs = collections.defaultdict(set)
    for f in glob.glob(D + "linkbases/*/ref_*.xml"):
        folder = os.path.basename(os.path.dirname(f))
        for h in set(re.findall(r'xlink:href="[^"#]*#ifrs-full_([^"]+)"', open(f, encoding="utf-8").read())):
            if h in textBlocks and byFolder.get(folder):
                refs[h].add(folder)
    tb2 = {}
    for h, fs in refs.items():
        specific = fs - {"ias_1"} or fs
        tb2[h] = sorted({t for f in specific for t in byFolder[f]})
    for o in out:
        add = ["ifrs-full:" + h for h, ts in tb2.items() if o["topic"] in ts]
        o["concepts"] = sorted(set(o["concepts"]) | set(add))
        o["injectedTextBlocks"] = len(add)

    # 1. drop text blocks spread over more than 3 topics; 2. [800610] becomes a topic
    tbmap = collections.defaultdict(set)
    for o in out:
        if o["kind"] == "disclosure" and not o.get("catalog"):
            for c in o["concepts"]:
                if c.endswith("Explanatory") or "AccountingPolicy" in c:
                    tbmap[c].add(o["topic"])
    spread = {c for c, t in tbmap.items() if len(t) > 3}
    for o in out:
        if o["topic"] == "dis-ifrs800610":
            o.pop("catalog", None)
        if o["kind"] == "disclosure" and not o.get("catalog") and o["topic"] != "dis-ifrs800610":
            before = len(o["concepts"])
            o["concepts"] = [c for c in o["concepts"] if c not in spread]
            o["injectedTextBlocks"] -= before - len(o["concepts"])

    # 3. IFRS 19 [890000] keeps only text blocks no other topic has
    where = collections.defaultdict(set)
    for o in out:
        if o["kind"] == "disclosure" and not o.get("catalog"):
            for c in o["concepts"]:
                if c.endswith("Explanatory"):
                    where[c].add(o["topic"])
    n890 = [o for o in out if o["topic"] == "dis-ifrs890000"][0]
    drop = {c for c in n890["concepts"] if c.endswith("Explanatory") and len(where[c]) > 1}
    n890["concepts"] = [c for c in n890["concepts"] if c not in drop]
    n890["injectedTextBlocks"] -= len(drop)
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out = build(sys.argv[1])
    json.dump(out, open(sys.argv[2], "w"), indent=0)
    print(sys.argv[2], len(out), "networks", dict(collections.Counter(o["kind"] for o in out)))


if __name__ == "__main__":
    main()
