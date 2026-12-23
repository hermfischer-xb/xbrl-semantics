#!/usr/bin/env python3
"""Stage 3b: which schema data points filers actually report, from a sample of complete submissions.

  sampleFillRates.py MANIFEST.tsv ELEMENTS.csv OUT_DIR [--root-from A --root-to B]

MANIFEST.tsv is the fetchList.py manifest of the sampled complete submission .txt files; ELEMENTS.csv is
the stage 2 inventory. Each submission's XML documents (the text between <XML> and </XML> in its
<DOCUMENT> blocks) are parsed; every element with text and every attribute gives a path, written like the
inventory's (namespaces dropped, attributes as @name). A path counts once per filing.

The sample's form group comes from the submission's own type line (CONFORMED SUBMISSION TYPE). Writes:
  sample-paths.csv   group, path, filings_with_path, filings, share, in_inventory (spec of the matching
                     inventory leaf, if any)
  sample-summary.csv group, filings, xml_documents, distinct_paths, paths_in_inventory, inventory_leaves
                     of the matching specification, inventory leaves seen at least once
"""
import collections, csv, os, re, sys
import xml.etree.ElementTree as ET

GROUPS = {"144": "144", "144/A": "144", "SCHEDULE 13D": "13D/G", "SCHEDULE 13D/A": "13D/G",
          "SCHEDULE 13G": "13D/G", "SCHEDULE 13G/A": "13D/G", "N-PX": "N-PX", "N-PX/A": "N-PX"}
SPEC_OF = {"144": "form144xmltechspec2-0", "13D/G": "schedule-13d-13g-tech-specs-23",
           "N-PX": "edgar-form-n-px-xml-technical-specification-31"}
XML_BLOCK = re.compile(rb"<XML>\s*(.*?)\s*</XML>", re.S | re.I)
SUBTYPE = re.compile(rb"CONFORMED SUBMISSION TYPE:\s*(.+)")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def paths(root):
    out = set()
    def walk(el, prefix):
        p = f"{prefix}/{local(el.tag)}" if prefix else local(el.tag)
        if el.text and el.text.strip() and len(el) == 0:
            out.add(p)
        for a, v in el.attrib.items():
            if v.strip() and not a.startswith("{http://www.w3.org/2001/XMLSchema-instance}"):
                out.add(f"{p}/@{local(a)}")
        for ch in el:
            walk(ch, p)
    walk(root, "")
    return out


def main():
    args = sys.argv[1:]
    manifest, elements, outDir = args[:3]
    rf = args[args.index("--root-from") + 1] if "--root-from" in args else None
    rt = args[args.index("--root-to") + 1] if "--root-to" in args else None
    os.makedirs(outDir, exist_ok=True)
    inv = collections.defaultdict(set)
    for r in csv.DictReader(open(elements)):
        inv[r["spec"]].add(r["path"])
    seen = collections.defaultdict(collections.Counter)
    filings, docs = collections.Counter(), collections.Counter()
    for r in csv.DictReader(open(manifest), delimiter="\t"):
        if not r["url"].endswith(".txt") or "/Archives/edgar/data/" not in r["url"] or not r["path"]:
            continue
        path = r["path"].replace(rf, rt, 1) if rf and rt else r["path"]
        data = open(path, "rb").read()
        m = SUBTYPE.search(data[:4000])
        g = GROUPS.get(m.group(1).decode().strip()) if m else None
        if g is None:
            continue
        filings[g] += 1
        found = set()
        for block in XML_BLOCK.findall(data):
            try:
                root = ET.fromstring(block)
            except ET.ParseError:
                continue
            docs[g] += 1
            found |= paths(root)
        for p in found:
            seen[g][p] += 1
    with open(os.path.join(outDir, "sample-paths.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "path", "filings_with_path", "filings", "share", "in_inventory"])
        for g in sorted(seen):
            spec = SPEC_OF[g]
            for p, n in sorted(seen[g].items(), key=lambda x: (-x[1], x[0])):
                w.writerow([g, p, n, filings[g], f"{n / filings[g]:.4f}", spec if p in inv[spec] else ""])
    with open(os.path.join(outDir, "sample-summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "filings", "xml_documents", "distinct_paths", "paths_in_inventory",
                    "inventory_leaves", "inventory_leaves_seen"])
        for g in sorted(seen):
            spec = SPEC_OF[g]
            ps = set(seen[g])
            w.writerow([g, filings[g], docs[g], len(ps), len(ps & inv[spec]), len(inv[spec]), len(ps & inv[spec])])
            print(f"{g}: {filings[g]} filings, {docs[g]} XML documents, {len(ps)} paths, "
                  f"{len(ps & inv[spec])} of {len(inv[spec])} inventory leaves seen")


if __name__ == "__main__":
    main()
