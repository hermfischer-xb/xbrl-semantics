#!/usr/bin/env python3
"""Build the RDF sample: SEC XBRL filings as N-Quads in named graphs, ready for an RDF store such as
Amazon Neptune (bulk loader format "nquads").

    buildRdfSample.py --out nquads/ --filings filings.tsv --zips DIR
                      --sections sections-two-filings.csv
                      --fasb-networks ../../common/standard-sections/generated/fasb-networks-2026.json
                      --fasb-meta <us-gaap-2026 package>/meta [--offline]

Needs Arelle (https://arelle.org; `pip install arelle-release`) to read the filings and their taxonomies.
SEC inline transformation values are read with Arelle's EDGAR/transform plug-in.

Graphs written (one .nq file each):
  graph/taxonomy/<prefix>          standard concepts, axes and members the filings use (us-gaap, srt, dei, ...)
  graph/taxonomy/fasb-meta-2026    FASB 2026 meta module: traits, class-subclass, dimensional equivalents
  graph/taxonomy/fasb-sections-2026 FASB standard sections (topics) and networks, with their concepts
  graph/filing/<accession>         the filing: its custom concepts and members, sections (cubes), facts,
                                   calculation relationships
  graph/inferred/section-match/2026-12-20  filer section -> FASB standard section matches from the census

Modelling choices (see README.md): concept IRIs carry no taxonomy year; every fact carries the core dimensions
concept, entity, period, unit (numeric facts) and language (text facts) with OIM 1.0 value conventions; each
axis is also a predicate from fact to member; a fact links to every filer section (cube) whose presentation
tree holds its concept and all its axes; facts identical in every aspect and value are merged.
"""
import argparse, csv, hashlib, json, os, re, sys
from collections import defaultdict
from decimal import Decimal

VOC = "https://exbee.dev/ns/xbrl-graph#"
ID = "https://exbee.dev/id/"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
RDF_PROPERTY = "http://www.w3.org/1999/02/22-rdf-syntax-ns#Property"
RDFS_LABEL = "http://www.w3.org/2000/01/rdf-schema#label"
XSD = "http://www.w3.org/2001/XMLSchema#"
RUN_DATE = "2026-12-20"

STD_NS_RE = re.compile(r"^https?://(?:xbrl\.)?(fasb\.org|sec\.gov)/([A-Za-z][A-Za-z0-9-]*)/(\d{4})")
IFRS_NS_RE = re.compile(r"^https?://xbrl\.ifrs\.org/taxonomy/[\d-]+/([a-z-]+)$")
UNIT_PREFIX = {"http://www.xbrl.org/2003/iso4217": "iso4217", "http://www.xbrl.org/2003/instance": "xbrli",
               "http://www.xbrl.org/2009/utr": "utr"}

# section titles, parsed as the census does ("{sort} - {Category} - {Title} (suffix)")
DEF_RE = re.compile(r"^\s*([^\s-][^-]*?)\s*-\s*(Document|Statement|Disclosure|Schedule)\s*-\s*(.*?)\s*$", re.I | re.S)
SUFFIX_RE = re.compile(r"\(\s*(details?(?:\s*[-–]?\s*(?:textuals?|narrative|\d+))?|narrative|tables?|polic(?:y|ies)|"
                       r"parentheticals?)\s*\)\s*$", re.I)
STATEMENT_UNITS = (("stm-sfp", "sfp"), ("stm-soi", "soi"), ("stm-soc", "soc"), ("stm-scf", "scf"),
                   ("stm-sheci", "she"), ("stm-spc", "she"))


# ---------------------------------------------------------------- N-Quads output
def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")


def iri(x):
    return "<" + x + ">"


def lit(v, dt=None, lang=None):
    s = '"' + esc(str(v)) + '"'
    if lang:
        return s + "@" + lang
    if dt:
        return s + "^^<" + XSD + dt + ">"
    return s


class Quads:
    """Collects quads per named graph; duplicates are dropped."""
    def __init__(self):
        self.g = defaultdict(dict)

    def add(self, graph, s, p, o):
        self.g[graph][(s, p, o)] = None

    def write(self, outDir, name, graph):
        path = os.path.join(outDir, name)
        with open(path, "w", encoding="utf-8") as fh:
            for s, p, o in self.g[graph]:
                fh.write("%s %s %s %s .\n" % (s, p, o, iri(graph)))
        return path, len(self.g[graph])


def V(local):
    return iri(VOC + local)


# ---------------------------------------------------------------- identifiers
def prefixOf(ns):
    m = STD_NS_RE.match(ns or "")
    if m:
        return m.group(2)
    m = IFRS_NS_RE.match(ns or "")
    if m:
        return m.group(1)
    return None


def conceptIri(qname, acc):
    p = prefixOf(qname.namespaceURI)
    return ID + ("concept/%s/%s" % (p, qname.localName) if p else "concept/ext/%s/%s" % (acc, qname.localName))


def qnameText(qname):
    p = prefixOf(qname.namespaceURI)
    return "%s:%s" % (p or qname.prefix or "ext", qname.localName)


def metaIri(prefixed):          # "us-gaap:Revenues" -> concept IRI (FASB meta files use these prefixes)
    p, _, n = prefixed.partition(":")
    return ID + "concept/%s/%s" % (p, n)


def oimTime(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def unitString(unit):
    def m(q):
        return "%s:%s" % (UNIT_PREFIX.get(q.namespaceURI, q.prefix), q.localName)
    num, den = unit.measures
    s = "*".join(sorted(m(q) for q in num))
    if den:
        s += "/" + "*".join(sorted(m(q) for q in den))
    return s


def camelLabel(name):
    name = re.sub(r"Member(MM)?$", "", name)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)


def roleSegment(role):
    return re.sub(r"[^A-Za-z0-9._-]", "_", role.rstrip("/").rsplit("/", 1)[-1])


def parseDefinition(defn):
    m = DEF_RE.match(defn or "")
    if not m:
        return "", "Other", "", (defn or "").strip()
    sort, cat, title = m.group(1), m.group(2).capitalize(), m.group(3)
    sub = ""
    s = SUFFIX_RE.search(title)
    if s:
        raw = re.sub(r"\s+", " ", s.group(1).lower())
        sub = ("Details" if raw.startswith("detail") or raw == "narrative" else "Tables" if raw.startswith("table")
               else "Policies" if raw.startswith("polic") else "Parenthetical")
        title = title[: s.start()].strip()
    if cat == "Disclosure" and not sub:
        sub = "Notes"
    return sort, cat, sub, title


def normTitle(t):
    return re.sub(r"\s+", " ", t.lower()).strip()


# ---------------------------------------------------------------- shared graphs
def addConcept(Q, graph, c, acc, isStd, year):
    """A concept, axis or member definition, from Arelle's ModelConcept."""
    s = iri(conceptIri(c.qname, acc))
    if c.isDimensionItem:
        kinds = ["Dimension"]
        Q.add(graph, s, iri(RDF_TYPE), iri(RDF_PROPERTY))       # axes are also used as predicates
    elif c.isHypercubeItem:
        kinds = ["Table"]
    elif c.type is not None and c.type.qname is not None and c.type.qname.localName == "domainItemType":
        kinds = ["Member"]
    elif c.isAbstract:
        kinds = ["LineItems" if c.name.endswith("LineItems") else "Abstract"]
    else:
        kinds = ["Concept"]
    for k in kinds:
        Q.add(graph, s, iri(RDF_TYPE), V(k))
    Q.add(graph, s, V("qname"), lit(qnameText(c.qname)))
    Q.add(graph, s, V("isStandard"), lit("true" if isStd else "false", "boolean"))
    label = c.label(lang="en", fallbackToQname=False)
    if label:
        Q.add(graph, s, iri(RDFS_LABEL), lit(label, lang="en"))
    doc = c.label(preferredLabel="http://www.xbrl.org/2003/role/documentation", lang="en", fallbackToQname=False)
    if doc:
        Q.add(graph, s, V("definition"), lit(doc, lang="en"))
    if kinds == ["Concept"]:
        if c.periodType:
            Q.add(graph, s, V("periodType"), lit(c.periodType))
        if c.balance:
            Q.add(graph, s, V("balance"), lit(c.balance))
        if c.baseXbrliType:
            Q.add(graph, s, V("baseType"), lit(c.baseXbrliType))
        if c.typeQname is not None:
            Q.add(graph, s, V("dataType"), lit(str(c.typeQname)))
    if isStd and year:
        Q.add(graph, s, V("taxonomyYear"), lit(year))


def addFasbMeta(Q, metaDir):
    """FASB us-gaap 2026 meta module: trait-concept, class-subclass, concept-dimensional-equivalent arcs."""
    graph = ID + "graph/taxonomy/fasb-meta-2026"

    def arcs(f):
        t = open(os.path.join(metaDir, f), encoding="utf-8").read()
        locs = {m.group(2): m.group(1) for m in re.finditer(r"xlink:href='[^'#]*#([^']+)' xlink:label='([^']+)'", t)}
        q = lambda lab: locs[lab].replace("_", ":", 1)
        return [(q(m.group(1)), q(m.group(2)), float(m.group(3))) for m in
                re.finditer(r"<link:definitionArc [^>]*xlink:from='([^']+)' xlink:to='([^']+)' order='([^']+)'", t)]

    named = set()
    traits = set()
    for trait, concept, _ in arcs("us-gaap-traitConcept-2026.xsd"):
        named.add(concept)
        Q.add(graph, iri(metaIri(concept)), V("hasTrait"), iri(metaIri(trait)))
        traits.add(trait)
    for t in traits:
        Q.add(graph, iri(metaIri(t)), iri(RDF_TYPE), V("Trait"))
        Q.add(graph, iri(metaIri(t)), iri(RDFS_LABEL), lit(camelLabel(t.split(":")[1]), lang="en"))
        Q.add(graph, iri(metaIri(t)), V("qname"), lit(t))
    for cls, sub, _ in arcs("us-gaap-classSubclass-2026.xsd"):
        Q.add(graph, iri(metaIri(sub)), V("subclassOf"), iri(metaIri(cls)))
        named.update((sub, cls))
    groups = defaultdict(list)
    for src, tgt, order in arcs("us-gaap-conceptDimensionalEquivalent-2026.xsd"):
        groups[src].append((order, tgt))
    for src, tg in groups.items():
        e = iri(ID + "equivalence/fasb-2026/" + src.replace(":", "/"))
        Q.add(graph, e, iri(RDF_TYPE), V("DimensionalEquivalence"))
        Q.add(graph, e, V("concept"), iri(metaIri(src)))
        for _, t in sorted(tg):
            local = t.split(":")[1]
            prop = "axis" if local.endswith("Axis") else "member" if local.endswith("Member") else "equivalentConcept"
            Q.add(graph, e, V(prop), iri(metaIri(t)))
            named.add(t)
        named.add(src)
    for c in named:     # the qname, so that concepts no filing uses can still be named in a query
        Q.add(graph, iri(metaIri(c)), V("qname"), lit(c))
    return graph, len(traits), len(groups)


def unitOf(topic):
    for pre, u in STATEMENT_UNITS:
        if topic.startswith(pre):
            return u
    return topic if topic.startswith("dis-") else None


def addFasbSections(Q, networksJson):
    """FASB standard sections at the level the census matched them: a disclosure topic (dis-leas) or a statement
    unit (sfp, soi, soc, scf, she), each with its networks and their concepts."""
    graph = ID + "graph/taxonomy/fasb-sections-2026"
    nets = json.load(open(networksJson))
    byUnit = defaultdict(list)
    for n in nets:
        u = unitOf(n["topic"])
        if u:
            byUnit[u].append(n)
    for u, ns in byUnit.items():
        s = iri(ID + "stdsec/fasb-2026/" + u)
        Q.add(graph, s, iri(RDF_TYPE), V("StandardSection"))
        Q.add(graph, s, V("code"), lit(u))
        if u.startswith("dis-"):
            title = min((n["title"] for n in ns), key=len)
        else:   # statement unit: its main network's title, up to the first comma
            main = [n for n in ns if n["topic"].startswith(dict(STATEMENT_UNITS[:5]).get("stm-" + u, "") or "stm-sheci")]
            title = min((n["title"] for n in (main or ns)), key=len).split(",")[0]
        Q.add(graph, s, iri(RDFS_LABEL), lit(title, lang="en"))
        for n in ns:
            ni = iri(ID + "stdnet/fasb-2026/" + roleSegment(n["role"]))
            Q.add(graph, ni, iri(RDF_TYPE), V("StandardNetwork"))
            Q.add(graph, ni, V("role"), iri(n["role"]))
            Q.add(graph, ni, iri(RDFS_LABEL), lit(n["title"], lang="en"))
            Q.add(graph, ni, V("section"), s)
            for c in n["concepts"]:
                Q.add(graph, ni, V("contains"), iri(metaIri(c)))
    return graph, len(byUnit)


# ---------------------------------------------------------------- filings
def numericLiteral(v):
    d = Decimal(str(v))
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".") or "0"
    return lit(s, "decimal")


def addFiling(Q, m, info, sectionRows, inferredGraph, stats):
    acc = info["accession"]
    fg = ID + "graph/filing/" + acc
    filing = iri(ID + "filing/" + acc)
    Q.add(fg, filing, iri(RDF_TYPE), V("Filing"))
    for k in ("accession", "form", "filingDate", "company"):
        if info.get(k):
            Q.add(fg, filing, V(k), lit(info[k], "date" if k == "filingDate" else None))
    Q.add(fg, filing, V("source"), iri(info["url"]))

    # concepts: standard ones go to their shared taxonomy graph, custom ones to the filing graph
    used = set()
    for f in m.facts:
        if f.concept is not None:
            used.add(f.concept)
            if f.context is not None:
                for d, v in f.context.qnameDims.items():
                    used.add(v.dimension)
                    if v.isExplicit and v.member is not None:
                        used.add(v.member)
    for arcrole in ("http://www.xbrl.org/2003/arcrole/parent-child", "http://www.xbrl.org/2003/arcrole/summation-item",
                    "https://xbrl.org/2023/arcrole/summation-item"):
        for r in m.relationshipSet(arcrole).modelRelationships:
            for c in (r.fromModelObject, r.toModelObject):
                if c is not None and hasattr(c, "qname"):
                    used.add(c)
    for c in used:
        p = prefixOf(c.qname.namespaceURI)
        yr = STD_NS_RE.match(c.qname.namespaceURI)
        graph = ID + "graph/taxonomy/" + p if p else fg
        addConcept(Q, graph, c, acc, bool(p), yr.group(3) if yr else None)
        if p:
            stats["taxonomyGraphs"].add(graph)
        else:
            Q.add(fg, iri(conceptIri(c.qname, acc)), V("definedBy"), filing)

    # sections (cubes): one per presentation link role
    pc = m.relationshipSet("http://www.xbrl.org/2003/arcrole/parent-child")
    cubes, presents, noteByTitle, segs = {}, {}, {}, set()
    for role in sorted(pc.linkRoleUris):
        rt = m.roleTypes.get(role)
        defn = rt[0].definition if rt else ""
        sort, cat, sub, title = parseDefinition(defn)
        seg = roleSegment(role)
        while seg in segs:
            seg += "_"
        segs.add(seg)
        cube = iri(ID + "cube/%s/%s" % (acc, seg))
        cubes[role] = cube
        Q.add(fg, cube, iri(RDF_TYPE), V("Cube"))
        Q.add(fg, cube, V("filing"), filing)
        Q.add(fg, cube, V("role"), iri(role))
        Q.add(fg, cube, V("category"), lit(cat))
        if sort:
            Q.add(fg, cube, V("sortCode"), lit(sort))
        if sub:
            Q.add(fg, cube, V("subtype"), lit(sub))
        Q.add(fg, cube, iri(RDFS_LABEL), lit(title or defn, lang="en"))
        if cat == "Disclosure" and sub == "Notes":
            noteByTitle[normTitle(title)] = cube
        names = set()
        for r in m.relationshipSet("http://www.xbrl.org/2003/arcrole/parent-child", role).modelRelationships:
            for c in (r.fromModelObject, r.toModelObject):
                if c is not None:
                    names.add(c.qname)
        presents[role] = names
        for q in names:
            Q.add(fg, cube, V("presents"), iri(conceptIri(q, acc)))
    # parent notes, as the census linked them (exact title, else "Title - ..." prefix)
    for role, cube in cubes.items():
        row = sectionRows.get(role)
        pt = row and (row["parent"] or row["parent_prefix"])
        if pt and pt in noteByTitle:
            Q.add(fg, cube, V("parentNote"), noteByTitle[pt])

    # calculation relationships (Calculations 1.0 and 1.1)
    n = 0
    for arcrole in ("http://www.xbrl.org/2003/arcrole/summation-item", "https://xbrl.org/2023/arcrole/summation-item"):
        for r in m.relationshipSet(arcrole).modelRelationships:
            if r.fromModelObject is None or r.toModelObject is None:
                continue
            n += 1
            rel = iri(ID + "rel/%s/calc-%d" % (acc, n))
            Q.add(fg, rel, iri(RDF_TYPE), V("SummationRelationship"))
            Q.add(fg, rel, V("total"), iri(conceptIri(r.fromModelObject.qname, acc)))
            Q.add(fg, rel, V("item"), iri(conceptIri(r.toModelObject.qname, acc)))
            Q.add(fg, rel, V("weight"), numericLiteral(r.weightDecimal))
            Q.add(fg, rel, V("arcrole"), iri(arcrole))
            if r.linkrole in cubes:
                Q.add(fg, rel, V("cube"), cubes[r.linkrole])
    stats["calc"] += n

    # facts
    merged = {}
    for f in m.facts:
        c, ctx = f.concept, f.context
        if c is None or ctx is None or f.isTuple:
            stats["skipped"] += 1
            continue
        if ctx.isForeverPeriod:
            pKey, pType, start, end = "forever", "forever", None, None
        elif ctx.isInstantPeriod:
            end = oimTime(ctx.instantDatetime)
            pKey, pType, start = end, "instant", None
        else:
            start, end = oimTime(ctx.startDatetime), oimTime(ctx.endDatetime)
            pKey, pType = start + "--" + end, "duration"
        scheme, ident = ctx.entityIdentifier
        dims = []
        for d, v in sorted(ctx.qnameDims.items(), key=lambda x: str(x[0])):
            if v.isExplicit:
                dims.append((d, v.memberQname, None))
            else:
                dims.append((d, None, v.typedMember.stringValue if v.typedMember is not None else ""))
        sig = "|".join("%s=%s" % (qnameText(d), qnameText(mq) if mq is not None else tv) for d, mq, tv in dims)
        unit = unitString(f.unit) if f.isNumeric and f.unit is not None else None
        lang = None if f.isNumeric else (f.xmlLang or None)
        if f.isNil:
            vKey = "nil"
        elif f.isNumeric:
            vKey = str(f.xValue)
        else:
            vKey = f.value
        key = (str(c.qname), pKey, scheme, ident, sig, unit, lang, vKey)
        if key in merged:
            merged[key]["ids"].append(f.id)
            if f.isNumeric and f.decimals and merged[key]["decimals"] not in (None, "INF"):
                if f.decimals == "INF" or int(f.decimals) > int(merged[key]["decimals"]):
                    merged[key]["decimals"] = f.decimals
            stats["merged"] += 1
            continue
        merged[key] = {"f": f, "ids": [f.id], "decimals": f.decimals if f.isNumeric else None, "pKey": pKey,
                       "pType": pType, "start": start, "end": end, "scheme": scheme, "ident": ident,
                       "dims": dims, "sig": sig, "unit": unit, "lang": lang}
    for key, x in merged.items():
        f = x["f"]
        c = f.concept
        fi = iri(ID + "fact/%s/%s" % (acc, hashlib.sha1(repr(key).encode()).hexdigest()[:16]))
        Q.add(fg, fi, iri(RDF_TYPE), V("Fact"))
        Q.add(fg, fi, V("filing"), filing)
        Q.add(fg, fi, V("concept"), iri(conceptIri(c.qname, acc)))
        # entity
        ent = iri(ID + "entity/%s/%s" % ("cik" if x["scheme"] == "http://www.sec.gov/CIK" else "other", x["ident"]))
        Q.add(fg, fi, V("entity"), ent)
        Q.add(fg, ent, iri(RDF_TYPE), V("Entity"))
        Q.add(fg, ent, V("scheme"), lit(x["scheme"]))
        Q.add(fg, ent, V("identifier"), lit(x["ident"]))
        if info.get("company"):
            Q.add(fg, ent, iri(RDFS_LABEL), lit(info["company"], lang="en"))
        Q.add(fg, filing, V("entity"), ent)
        # period
        if x["pType"] != "forever":
            per = iri(ID + "period/" + x["pKey"])
            Q.add(fg, fi, V("period"), per)
            Q.add(fg, per, iri(RDF_TYPE), V("Period"))
            Q.add(fg, per, V("periodType"), lit(x["pType"]))
            Q.add(fg, per, V("end"), lit(x["end"], "dateTime"))
            if x["start"]:
                Q.add(fg, per, V("start"), lit(x["start"], "dateTime"))
                Q.add(fg, per, V("oimValue"), lit(x["start"] + "/" + x["end"]))
                days = (f.context.endDatetime - f.context.startDatetime).days
                Q.add(fg, per, V("days"), lit(days, "integer"))
            else:
                Q.add(fg, per, V("oimValue"), lit(x["end"]))
        # unit
        if x["unit"]:
            un = iri(ID + "unit/" + x["unit"].replace("/", "-per-"))
            Q.add(fg, fi, V("unit"), un)
            Q.add(fg, un, iri(RDF_TYPE), V("Unit"))
            Q.add(fg, un, V("oimValue"), lit(x["unit"]))
        # dimensions: axis as predicate, plus onAxis and a signature for "no other axes" tests
        Q.add(fg, fi, V("dimSignature"), lit(x["sig"]))
        for d, mq, tv in x["dims"]:
            axis = iri(conceptIri(d, acc))
            Q.add(fg, fi, V("onAxis"), axis)
            Q.add(fg, fi, axis, iri(conceptIri(mq, acc)) if mq is not None else lit(tv))
        # value
        if f.isNil:
            Q.add(fg, fi, V("isNil"), lit("true", "boolean"))
        elif f.isNumeric:
            Q.add(fg, fi, V("value"), numericLiteral(f.xValue))
            if x["decimals"] and x["decimals"] != "INF":
                Q.add(fg, fi, V("decimals"), lit(int(x["decimals"]), "integer"))
        else:
            bt = c.baseXbrliType
            typeName = c.typeQname.localName if c.typeQname is not None else ""
            if typeName in ("enumerationItemType", "enumerationSetItemType"):
                Q.add(fg, fi, V("value"), lit(f.value))
                for u in (f.value or "").split():
                    ns, _, local = u.partition("#")
                    p = prefixOf(ns)
                    Q.add(fg, fi, V("enumerationValue"),
                          iri(ID + ("concept/%s/%s" % (p, local) if p else "concept/ext/%s/%s" % (acc, local))))
            elif bt == "booleanItemType":
                Q.add(fg, fi, V("value"), lit(str(f.xValue).lower(), "boolean"))
            elif bt == "dateItemType":
                Q.add(fg, fi, V("value"), lit(f.value.strip(), "date"))
            elif bt == "durationItemType":
                Q.add(fg, fi, V("value"), lit(f.value.strip(), "duration"))
            else:
                Q.add(fg, fi, V("value"), lit(f.value, lang=x["lang"]))
            if x["lang"]:
                Q.add(fg, fi, V("language"), lit(x["lang"]))
        for i in x["ids"]:
            if i:
                Q.add(fg, fi, V("sourceElementId"), lit(i))
        # cubes: every section whose tree holds the concept and all the fact's axes
        need = {c.qname} | {d for d, _, _ in x["dims"]}
        for role, names in presents.items():
            if need <= names:
                Q.add(fg, fi, V("inCube"), cubes[role])
                stats["factCubeLinks"] += 1
        stats["facts"] += 1

    # inferred: census section matches (variant C, final run)
    for role, row in sectionRows.items():
        if role not in cubes or row["c_aligned"] != "1" or not row["c_unit"]:
            continue
        mt = iri(ID + "match/%s/%s" % (acc, roleSegment(role)))
        G = inferredGraph
        Q.add(G, mt, iri(RDF_TYPE), V("SectionMatch"))
        Q.add(G, mt, V("filerSection"), cubes[role])
        Q.add(G, mt, V("standardSection"), iri(ID + "stdsec/fasb-2026/" + row["c_unit"]))
        Q.add(G, mt, V("route"), lit(row["c_route"]))
        nS = int(row["nS"] or 0)
        if row["b_overlap"]:
            Q.add(G, mt, V("overlap"), lit(int(row["b_overlap"]), "integer"))
            if nS:
                Q.add(G, mt, V("score"), lit(round(int(row["b_overlap"]) / nS, 3), "decimal"))
        if row["b_margin"] not in ("", "inf"):
            Q.add(G, mt, V("margin"), lit(row["b_margin"], "decimal"))
        if row["b_second_unit"]:
            Q.add(G, mt, V("runnerUp"), iri(ID + "stdsec/fasb-2026/" + row["b_second_unit"]))
        Q.add(G, mt, V("method"), lit("section-match census, variant C (final)"))
        Q.add(G, mt, V("runDate"), lit(RUN_DATE, "date"))
        stats["matches"] += 1
    return fg


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--filings", required=True, help="TSV: accession form filingDate company cik zip doc")
    ap.add_argument("--zips", required=True, help="folder holding the filings' XBRL zips")
    ap.add_argument("--sections", required=True)
    ap.add_argument("--fasb-networks", required=True)
    ap.add_argument("--fasb-meta", required=True)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    from arelle import Cntlr
    cntlr = Cntlr.Cntlr(logFileName="logToBuffer")
    cntlr.webCache.workOffline = a.offline
    pm = cntlr._pluginManager
    if pm.addPluginModule("EDGAR/transform"):
        pm.reset()
        cntlr.modelManager.customTransforms = None
        cntlr.modelManager.loadCustomTransforms()
    else:
        print("warning: EDGAR/transform plug-in not found; facts using SEC transforms will have no value", file=sys.stderr)

    filings = list(csv.DictReader(open(a.filings, encoding="utf-8"), delimiter="\t"))
    accs = {r["accession"] for r in filings}
    sections = defaultdict(dict)
    for r in csv.DictReader(open(a.sections, newline="", encoding="utf-8")):
        if r["accession"] in accs:
            sections[r["accession"]][r["role"]] = r
    os.makedirs(a.out, exist_ok=True)
    Q = Quads()
    stats = defaultdict(int)
    stats["taxonomyGraphs"] = set()
    inferred = ID + "graph/inferred/section-match/" + RUN_DATE
    filingGraphs = []
    for info in filings:
        acc = info["accession"]
        info["url"] = "https://www.sec.gov/Archives/edgar/data/%s/%s/" % (info["cik"], acc.replace("-", ""))
        m = cntlr.modelManager.load(os.path.join(a.zips, info["zip"]) + "/" + info["doc"])
        bad = sum(1 for f in m.facts if f.value == "(ixTransformValueError)")
        if bad:
            print("warning: %s has %d facts with untransformed values" % (acc, bad), file=sys.stderr)
        if not sections[acc]:
            print("warning: %s has no census section rows" % acc, file=sys.stderr)
        filingGraphs.append((acc, addFiling(Q, m, info, sections[acc], inferred, stats)))
        m.close()
    metaGraph, nTraits, nEquiv = addFasbMeta(Q, a.fasb_meta)
    secGraph, nUnits = addFasbSections(Q, a.fasb_networks)

    written = []
    for g in sorted(stats["taxonomyGraphs"]):
        written.append(Q.write(a.out, "taxonomy-%s.nq" % g.rsplit("/", 1)[-1], g))
    written.append(Q.write(a.out, "taxonomy-fasb-meta-2026.nq", metaGraph))
    written.append(Q.write(a.out, "taxonomy-fasb-sections-2026.nq", secGraph))
    for acc, g in filingGraphs:
        written.append(Q.write(a.out, "filing-%s.nq" % acc, g))
    written.append(Q.write(a.out, "inferred-section-match-%s.nq" % RUN_DATE, inferred))
    for path, n in written:
        print("%-60s %8d quads" % (os.path.basename(path), n))
    print("facts %d (merged duplicates %d, skipped %d), fact-cube links %d, calculation relationships %d, "
          "section matches %d, traits %d, dimensional equivalences %d, standard sections %d"
          % (stats["facts"], stats["merged"], stats["skipped"], stats["factCubeLinks"], stats["calc"],
             stats["matches"], nTraits, nEquiv, nUnits))


if __name__ == "__main__":
    main()
