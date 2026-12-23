#!/usr/bin/env python3
"""Stage 2: inventory of the EDGAR XML technical-specification schemas.

  xmlSchemaInventory.py SPECS_DIR OUT_DIR

SPECS_DIR holds one folder per unpacked technical-specification ZIP (inner ZIPs unpacked too). In each
folder every *.xsd and *.xsd.xml outside sample folders is read (some specifications ship schemas with a
.xml suffix). Global elements that no other declaration in the same specification refers to are taken as
document roots, and each root is walked through element references, named and inline types, groups,
attribute groups and type extension, down to leaves (simple-typed elements and attributes).

Writes to OUT_DIR:
  elements.csv   one row per leaf: spec, root, path, leaf, type, builtin base, enumeration count,
                 minOccurs, maxOccurs, the innermost repeating ancestor (a table), documentation text
  specs.csv      one row per specification: schema files, roots, leaves, repeating groups,
                 enumerated leaves, identifier-like leaves, and the submission types it enumerates
  submission-types.csv   spec, submission type value, from which leaf (headerData/submissionType only:
                 attachment and related-form type lists are not the forms a specification defines)

Namespaces are resolved per file; declarations are keyed by (target namespace, local name). A type
that refers back to itself is walked once per path. This reads schemas only: no filings.
"""
import collections, csv, os, re, sys
import xml.etree.ElementTree as ET

XS = "http://www.w3.org/2001/XMLSchema"
Q = lambda n: f"{{{XS}}}{n}"
IDENT = re.compile(r"(cik|cusip|isin|(^|[^a-z])lei|figi|sedol|ticker|crd|seriesid|classid|filenumber|"
                   r"irsnumber|(^|[^a-z])ein($|[^a-z])|ccc|sec(file)?no)", re.I)
SUBTYPE = re.compile(r"^submissionType$")  # the header's submission type; document and related-form types are not forms


def schemaFiles(specDir):
    for root, dirs, files in os.walk(specDir):
        if re.search(r"sample", root, re.I):
            continue
        for f in files:
            if f.lower().endswith((".xsd", ".xsd.xml")):
                yield os.path.join(root, f)


class Spec:
    def __init__(self, name, files):
        self.name = name
        self.decl = {k: {} for k in ("element", "complexType", "simpleType", "group", "attributeGroup", "attribute")}
        self.refs = set()  # (ns, name) of global elements referred to
        self.files = []
        for path in files:
            try:
                nsmap, tree = self.parse(path)
            except ET.ParseError as e:
                print(f"skip {path}: {e}", file=sys.stderr)
                continue
            root = tree.getroot()
            if root.tag != Q("schema"):
                continue
            self.files.append(path)
            tns = root.get("targetNamespace", "")
            for child in root:
                kind = child.tag.replace(f"{{{XS}}}", "")
                if kind in self.decl and child.get("name"):
                    child.set("__tns", tns)
                    child.set("__file", os.path.basename(path))
                    self.decl[kind][(tns, child.get("name"))] = (child, nsmap, tns)
            for el in root.iter(Q("element")):
                if el.get("ref"):
                    self.refs.add(self.qname(el.get("ref"), nsmap, tns))

    @staticmethod
    def parse(path):
        nsmap = {}
        for event, (prefix, uri) in ET.iterparse(path, events=("start-ns",)):
            nsmap.setdefault(prefix, uri)
        return nsmap, ET.parse(path)

    @staticmethod
    def qname(value, nsmap, tns):
        if value is None:
            return None
        if ":" in value:
            p, n = value.split(":", 1)
            return (nsmap.get(p, p), n)
        return (nsmap.get("", tns if "" not in nsmap else nsmap[""]), value)

    def find(self, kind, qn):
        if qn in self.decl[kind]:
            return self.decl[kind][qn]
        for (ns, n), v in self.decl[kind].items():  # chameleon includes: same local name, other namespace
            if n == qn[1]:
                return v
        return None

    def roots(self):
        out = []
        for (ns, n), v in self.decl["element"].items():
            if (ns, n) not in self.refs:
                out.append(v)
        return out

    # ---- simple types
    def simpleInfo(self, node, nsmap, tns, seen=()):
        """(builtin base, enumeration values) of a simpleType node or a type QName."""
        if node is None:
            return "", []
        if isinstance(node, tuple):  # a QName
            if node[0] == XS:
                return node[1], []
            d = self.find("simpleType", node)
            if d is None or node in seen:
                return node[1], []
            return self.simpleInfo(d[0], d[1], d[2], seen + (node,))
        enums = [e.get("value") for e in node.iter(Q("enumeration"))]
        r = node.find(Q("restriction"))
        if r is not None:
            base = self.qname(r.get("base"), nsmap, tns)
            if base is not None:
                b, more = self.simpleInfo(base, nsmap, tns, seen)
                return b, enums or more
            inner = r.find(Q("simpleType"))
            if inner is not None:
                b, more = self.simpleInfo(inner, nsmap, tns, seen)
                return b, enums or more
        if node.find(Q("union")) is not None:
            return "union", enums
        if node.find(Q("list")) is not None:
            return "list", enums
        return "", enums


def doc(node):
    for d in node.iter(Q("documentation")):
        if d.text and d.text.strip():
            return " ".join(d.text.split())[:240]
    return ""


class Walker:
    def __init__(self, spec, rootName):
        self.s, self.root, self.rows = spec, rootName, []

    def element(self, el, nsmap, tns, path, repeat, stack):
        if el.get("ref"):
            qn = self.s.qname(el.get("ref"), nsmap, tns)
            d = self.s.find("element", qn)
            name = qn[1]
            minO, maxO = el.get("minOccurs", "1"), el.get("maxOccurs", "1")
            if d is None:
                self.leaf(path + [name], name, "", "", [], minO, maxO, repeat, doc(el))
                return
            target, nsmap2, tns2 = d
        else:
            target, nsmap2, tns2, name = el, nsmap, tns, el.get("name")
            minO, maxO = el.get("minOccurs", "1"), el.get("maxOccurs", "1")
        p = path + [name]
        rep = "/".join(p) if maxO not in ("1", "0") else repeat
        if len(p) > 40:
            return
        tq = self.s.qname(target.get("type"), nsmap2, tns2)
        inlineC, inlineS = target.find(Q("complexType")), target.find(Q("simpleType"))
        if inlineC is not None:
            self.complex(inlineC, nsmap2, tns2, p, rep, stack, maxO, minO, doc(target) or doc(el))
        elif inlineS is not None:
            b, enums = self.s.simpleInfo(inlineS, nsmap2, tns2)
            self.leaf(p, name, "(inline)", b, enums, minO, maxO, rep, doc(target) or doc(el))
        elif tq is not None and tq[0] != XS and self.s.find("complexType", tq) is not None:
            if tq in stack:
                self.leaf(p, name, tq[1] + " (recursive)", "", [], minO, maxO, rep, "")
                return
            c, n3, t3 = self.s.find("complexType", tq)
            self.complex(c, n3, t3, p, rep, stack + (tq,), maxO, minO, doc(target) or doc(el), tq[1])
        else:
            b, enums = self.s.simpleInfo(tq, nsmap2, tns2) if tq else ("anyType", [])
            self.leaf(p, name, tq[1] if tq else "", b, enums, minO, maxO, rep, doc(target) or doc(el))

    def complex(self, c, nsmap, tns, path, repeat, stack, maxO, minO, docText, typeName="(inline)"):
        before = len(self.rows)
        sc = c.find(Q("simpleContent"))
        if sc is not None:  # text value with attributes: the element itself is a leaf
            ext = sc.find(Q("extension"))
            if ext is None:  # an Element with no children is falsy, so no `or` here
                ext = sc.find(Q("restriction"))
            base = self.s.qname(ext.get("base"), nsmap, tns) if ext is not None else None
            b, enums = self.s.simpleInfo(base, nsmap, tns) if base else ("", [])
            self.leaf(path, path[-1], typeName, b, enums, minO, maxO, repeat, docText)
            if ext is not None:
                self.attrs(ext, nsmap, tns, path, repeat, stack)
            return
        cc = c.find(Q("complexContent"))
        body = c
        if cc is not None:
            ext = cc.find(Q("extension"))
            if ext is None:
                ext = cc.find(Q("restriction"))
            if ext is not None:
                base = self.s.qname(ext.get("base"), nsmap, tns)
                if ext.tag == Q("extension") and base and base[0] != XS and base not in stack:
                    d = self.s.find("complexType", base)
                    if d is not None:
                        self.complex(d[0], d[1], d[2], path, repeat, stack + (base,), maxO, minO, "", base[1])
                body = ext
        self.particles(body, nsmap, tns, path, repeat, stack)
        self.attrs(body, nsmap, tns, path, repeat, stack)
        if len(self.rows) == before:  # empty content: a flag element
            self.leaf(path, path[-1], typeName + " (empty)", "", [], minO, maxO, repeat, docText)

    def particles(self, node, nsmap, tns, path, repeat, stack):
        for ch in node:
            if ch.tag == Q("element"):
                self.element(ch, nsmap, tns, path, repeat, stack)
            elif ch.tag in (Q("sequence"), Q("choice"), Q("all")):
                rep = "/".join(path) + "/(" + ch.tag.split("}")[1] + ")" if ch.get("maxOccurs", "1") not in ("1", "0") else repeat
                self.particles(ch, nsmap, tns, path, rep, stack)
            elif ch.tag == Q("group") and ch.get("ref"):
                qn = self.s.qname(ch.get("ref"), nsmap, tns)
                d = self.s.find("group", qn)
                if d is not None and qn not in stack:
                    rep = "/".join(path) + f"/({qn[1]})" if ch.get("maxOccurs", "1") not in ("1", "0") else repeat
                    self.particles(d[0], d[1], d[2], path, rep, stack + (qn,))

    def attrs(self, node, nsmap, tns, path, repeat, stack):
        for ch in node:
            if ch.tag == Q("attribute"):
                if ch.get("ref"):
                    qn = self.s.qname(ch.get("ref"), nsmap, tns)
                    d = self.s.find("attribute", qn)
                    name, tgt, n2, t2 = qn[1], *(d if d else (ch, nsmap, tns))
                else:
                    name, tgt, n2, t2 = ch.get("name"), ch, nsmap, tns
                tq = self.s.qname(tgt.get("type"), n2, t2)
                inl = tgt.find(Q("simpleType"))
                b, enums = self.s.simpleInfo(inl if inl is not None else tq, n2, t2) if (inl is not None or tq) else ("", [])
                self.leaf(path + ["@" + name], "@" + name, tq[1] if tq else "(inline)", b, enums,
                          "1" if ch.get("use") == "required" else "0", "1", repeat, doc(tgt))
            elif ch.tag == Q("attributeGroup") and ch.get("ref"):
                qn = self.s.qname(ch.get("ref"), nsmap, tns)
                d = self.s.find("attributeGroup", qn)
                if d is not None and qn not in stack:
                    self.attrs(d[0], d[1], d[2], path, repeat, stack + (qn,))

    def leaf(self, path, name, typ, base, enums, minO, maxO, repeat, docText):
        self.rows.append([self.s.name, self.root, "/".join(path), name, typ, base, len(enums),
                          minO, maxO, repeat or "", docText, enums])


def main():
    specsDir, outDir = sys.argv[1], sys.argv[2]
    os.makedirs(outDir, exist_ok=True)
    allRows, specRows, subRows = [], [], []
    for name in sorted(os.listdir(specsDir)):
        d = os.path.join(specsDir, name)
        if not os.path.isdir(d):
            continue
        spec = Spec(name, sorted(schemaFiles(d)))
        rows = []
        roots = spec.roots()
        for el, nsmap, tns in roots:
            w = Walker(spec, f'{el.get("name")} ({el.get("__file")})')  # same root name can come from several schemas
            w.element(el, nsmap, tns, [], "", ())
            rows.extend(w.rows)
        # one row per distinct leaf path (the same root can be declared in several files)
        seen, uniq = set(), []
        for r in rows:
            if (r[1], r[2]) not in seen:
                seen.add((r[1], r[2])); uniq.append(r)
        subs = collections.OrderedDict()
        for r in uniq:
            if SUBTYPE.search(r[3].lstrip("@")) and r[11]:
                for v in r[11]:
                    subs.setdefault(v, r[2])
        for v, p in subs.items():
            subRows.append([name, v, p])
        reps = {r[9] for r in uniq if r[9]}
        specRows.append([name, len(spec.files), len(roots), ";".join(sorted({r[1] for r in uniq})), len(uniq),
                         len(reps), sum(1 for r in uniq if r[6]), sum(1 for r in uniq if IDENT.search(r[3])),
                         ";".join(subs)])
        allRows.extend(uniq)
        print(f"{name}: files {len(spec.files)} roots {len(roots)} leaves {len(uniq)} tables {len(reps)} "
              f"submission types {len(subs)}")
    with open(os.path.join(outDir, "elements.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spec", "root", "path", "leaf", "type", "base", "enum_count", "minOccurs", "maxOccurs",
                    "repeating_ancestor", "documentation"])
        w.writerows(r[:11] for r in allRows)
    with open(os.path.join(outDir, "specs.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spec", "schema_files", "roots", "root_names", "leaves", "repeating_groups",
                    "enumerated_leaves", "identifier_leaves", "submission_types"])
        w.writerows(specRows)
    with open(os.path.join(outDir, "submission-types.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spec", "submission_type", "from_leaf"])
        w.writerows(subRows)


if __name__ == "__main__":
    main()
