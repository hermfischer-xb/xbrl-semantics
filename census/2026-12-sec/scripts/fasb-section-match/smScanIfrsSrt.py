#!/usr/bin/env python3
"""IFRS + SRT variant of smScanIfrsV2.py (2026-12-20): prefix:local network matching for ifrs-full and srt, network
file from $NETFILE (srt/ifrs-srt-networks.json = IFRS 2025 + the 46 SRT entries), learned v2 mapping via IFRS_EXTRA_TB.
Extra columns c_srt_aligned / c_srt_units.

ifrs-v2 variant of smScanIfrs.py (2026-12-20): same scoring, plus
  - IFRS_EXTRA_TB=<json {local name: topic}>: extra text-block -> topic mappings (learned from the filings), added to
    the text-block topic sets of variants A and B;
  - DUMP_ALL=1: write the per-section rows for every filing (not only the 5% sample), with nt (normalized title),
    tb_names (ifrs-full "Explanatory" items of the section) and split (sha1(accession) % 2: 0 learn, 1 evaluate).

IFRS variant of smScanFinal.py (2026-12-20): the final A/B/C scoring of IFRS-basis filings
against the IFRS 2025 networks (ifrs/ifrs-networks-2025.json) instead of FASB. Differences from smScanFinal.py:
  S_std = ifrs-full items; text blocks are names ending "Explanatory"; variant B drops the dis-ifrs800500 catalog;
  title keyword soi adds "profit or loss" / "profit and loss"; the C title route counts for ifrs-basis filings;
  extra columns ifrs_concepts / ifrs_concepts_not2025 / ifrs_years. Run on the IFRS-basis subset feed only.

FINAL variant of smScan.py (2026-12-20): A, B and C rerun with
  - broader title-suffix parsing (Detail*, Details Textual/Narrative, Narrative, numbered Details -> Details;
    Table -> Tables; Policy -> Policies; Parentheticals -> Parenthetical), per-suffix reclass counts;
  - deterministic network tie-break: larger overlap, then smaller |N|, then role URI ascending;
  - C statement title route only when the filing basis is us-gaap (IFRS title types -> c_*_type_only);
  - c4p (reported only): like c4s against the FASB title up to its first comma.
(The earlier smScan.py, which produced the first A, B and C runs, is not included.)

FASB section-match census: how well filers' presentation sections line up with FASB us-gaap 2026 networks.

  smScan.py FEED.tsv OUTDIR SHARD NSHARDS [LIMIT]

Read-only over the cached EDGAR zips (no network). Per shard it appends to:
  OUTDIR/filings-SHARD.csv    one row per filing
  OUTDIR/sections-SHARD.csv   one row per section, only for the 5% sample (sha1(accession) % 20 == 0)
  OUTDIR/nonetitles-SHARD.tsv normalized titles of graded-none disclosure sections, 10-K and 10-Q only
  OUTDIR/done-SHARD.txt       resumability

Method:
- sections = extended-link roles of the filing's extension presentation linkbase; roleType definition
  "{sort} - {Category} - {Title}"; subtype from the title suffix; Disclosure with no suffix = Notes.
  Document category, and sections whose scoring items are all dei, are "cover" (not scored).
- scoring items drop names ending Abstract/Axis/Member/Domain/Table/LineItems on both sides.
  S = section items, S_std = its us-gaap local names, N = a FASB network's us-gaap local names.
  best = max |S_std & N|, ties to smaller |N|; score = overlap/|S|; margin = best / best of another unit.
  strong: score >= .6 and margin >= 2; weak: score >= .3; none otherwise.
- units: stm-sfp-* sfp, stm-soi* soi, stm-soc soc, stm-scf-* scf, stm-sheci + stm-spc she, each dis-* topic;
  stm-com skipped.
- a numeric fact belongs to a section if its concept is a locator in the role and every axis on the fact is too.
"""
import csv, hashlib, json, math, os, re, sys, time, zipfile
from collections import Counter, defaultdict
from urllib.parse import urlparse
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
# Local mirror of standard schemas in URL layout (<root>/https/xbrl.fasb.org/...), e.g. an Arelle web cache.
CACHE = os.path.expanduser(os.environ.get("XBRL_CACHE", "~/xbrl-cache"))
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
XBRLI = "{http://www.xbrl.org/2003/instance}"
XBRLDI = "{http://xbrl.org/2006/xbrldi}"
LINK = "{http://www.xbrl.org/2003/linkbase}"
XL = "{http://www.w3.org/1999/xlink}"
XS = "{http://www.w3.org/2001/XMLSchema}"
NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"
FACT_TAGS = {IX + "nonFraction": 1, IX + "fraction": 1, IX + "nonNumeric": 0}
NONITEM_NS = {"http://www.xbrl.org/2003/instance", "http://www.xbrl.org/2003/linkbase",
              "http://www.w3.org/1999/xlink", "http://xbrl.org/2006/xbrldi"}
STD_HOSTS = ("fasb.org", "xbrl.sec.gov", "xbrl.ifrs.org", "xbrl.org")
USGAAP_RE = re.compile(r"^http://fasb\.org/us-gaap/\d{4}")
IFRS_RE = re.compile(r"^https?://xbrl\.ifrs\.org/")
IFRSFULL_RE = re.compile(r"^https?://xbrl\.ifrs\.org/taxonomy/([0-9-]+)/ifrs-full")
NETFILE = os.environ.get("NETFILE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "ifrs",
                                                    "ifrs-networks-2025.json")
SRT_RE = re.compile(r"^http://fasb\.org/srt/\d{4}")
KEY_RES = [("ifrs-full", IFRSFULL_RE), ("srt", SRT_RE)]
KEY_FAMS = {f for f, _ in KEY_RES}
IFRS2025 = set()
FFD_RE = re.compile(r"^http://xbrl\.sec\.gov/ffd/")
DEI_RE = re.compile(r"^http://xbrl\.sec\.gov/dei/")
DROP_RE = re.compile(r"(Abstract|Axis|Member|Domain|Table|LineItems)$")
DEF_RE = re.compile(r"^\s*([^\s-][^-]*?)\s*-\s*(Document|Statement|Disclosure|Schedule)\s*-\s*(.*?)\s*$", re.I | re.S)
SUFFIXES = ["(Details Narrative)", "(Details)", "(Tables)", "(Policies)", "(Parenthetical)"]
ORIG_SUFFIX = {x.lower() for x in SUFFIXES}
SUFFIX_RE = re.compile(r"\(\s*(details?(?:\s*[-–]?\s*(?:textuals?|narrative|\d+))?|narrative|tables?|polic(?:y|ies)|"
                       r"parentheticals?)\s*\)\s*$", re.I)
STD_URL_RE = re.compile(r"^https?://xbrl\.(fasb\.org|sec\.gov)/([a-z-]+)/(\d{4})(q\d)?/")

# variant b = the same scoring without dis-ctbl ("Comprehensive Text Block List", a catalog of 763 text blocks)
BKEYS = ["stmt_strong", "stmt_weak", "stmt_none", "stmt_title_agree", "stmt_strong_titled", "stmt_strong_title_agree",
         "disc_strong", "disc_weak", "disc_none", "notes_strong", "notes_weak", "notes_none", "notes_tb", "disc_tb",
         "disc_tb_agree", "disc_strong_tb", "disc_strong_tb_agree", "sched_strong", "sched_weak", "sched_none",
         "other_strong", "other_weak", "other_none", "num_in_strong", "custom_num_in_strong"]
CKEYS = ["c_stmt", "c_stmt_aligned", "c_stmt_by_title", "c_stmt_by_unit", "c_paren", "c_paren_aligned", "c_notes",
         "c_notes_aligned", "c_notes_by_strong", "c_notes_by_tb", "c_tdp", "c_tdp_own", "c_tdp_inherited",
         "c_tdp_inherited_exact", "c_tdp_inherited_prefix", "c_disc_aligned", "c_disc_unaligned", "c_c4", "c_c4s",
         "c_sched_aligned", "c_other_aligned", "c_num_in_aligned", "c_custom_num_in_aligned", "c_num_in_own",
         "c_custom_num_in_own", "c_stmt_type_only", "c_paren_type_only", "c_c4p", "c_srt_aligned"]
STM_UNITS = {"sfp", "soi", "soc", "scf", "she"}
COLS = ["accession", "cik", "form", "filingDate", "kind", "group", "basis", "sections", "cover", "empty",
        "scored", "stmt", "stmt_strong", "stmt_weak", "stmt_none", "stmt_titled", "stmt_title_agree",
        "stmt_strong_titled", "stmt_strong_title_agree",
        "disc", "disc_strong", "disc_weak", "disc_none", "notes", "notes_strong", "notes_weak", "notes_none",
        "notes_tb", "td", "td_linked", "td_linked_prefix", "disc_tb", "disc_tb_agree", "disc_strong_tb", "disc_strong_tb_agree",
        "sched", "sched_strong", "sched_weak", "sched_none", "other", "other_strong", "other_weak", "other_none",
        "numeric", "num_in_strong", "num_in_none", "custom_numeric", "custom_num_in_strong", "usgaap_numeric",
        "ifrs_numeric"] + ["b_" + k for k in BKEYS] + CKEYS + ["ifrs_concepts", "ifrs_concepts_not2025",
        "unresolved_locs", "best_units", "suffix_reclass", "c_srt_units", "ifrs_years", "secs", "error"]
INTCOLS = COLS[7:COLS.index("best_units")]
SECTION_COLS = ["accession", "form", "group", "role", "definition", "category", "subtype", "nS", "nStd",
                "best_unit", "best_network", "overlap", "score", "second_unit", "second_overlap", "margin", "grade",
                "title_type", "tb_topics", "parent", "parent_prefix", "b_best_unit", "b_overlap", "b_second_unit",
                "b_second_overlap", "b_margin", "b_grade", "b_tb_topics", "c_aligned", "c_route", "c_unit", "c4_topic",
                "c4s_topic", "c4p_topic", "nt", "tb_names", "split"]

GROUPS = [("10-K", {"10-K"}), ("10-K/A", {"10-K/A"}), ("10-Q", {"10-Q"}), ("10-Q/A", {"10-Q/A"}),
          ("20-F", {"20-F"}), ("40-F", {"40-F"}), ("6-K", {"6-K"}), ("8-K", {"8-K"}),
          ("N-CSR/N-CSRS", {"N-CSR", "N-CSRS", "N-CSR/A", "N-CSRS/A"}), ("485BPOS/497", {"485BPOS", "497"}),
          ("S-1/F-1", {"S-1", "S-1/A", "F-1", "F-1/A"}), ("SD", {"SD"})]
FEE = "fee exhibits (EX-FILING FEES)"


def unitOf(topic):
    for pre, u in (("stm-sfp", "sfp"), ("stm-soi", "soi"), ("stm-soc", "soc"), ("stm-scf", "scf"),
                   ("stm-sheci", "she"), ("stm-spc", "she")):
        if topic.startswith(pre):
            return u
    return topic if topic.startswith("dis-") else None


def c4norm(t):
    t = re.sub(r"[^a-z0-9 ]", " ", t.lower())
    return " ".join(w for w in t.split() if w not in ("and", "the", "of"))


def c4sing(t):
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in t.split())


TITLE_TOPIC, TITLE_TOPIC_S, TITLE_TOPIC_P = {}, {}, {}


def loadTitles():
    for e in json.load(open(NETFILE)):
        if e["topic"].startswith("dis-") and not e.get("catalog"):
            n = c4norm(e["title"])
            TITLE_TOPIC.setdefault(n, e["topic"])
            TITLE_TOPIC_S.setdefault(c4sing(n), e["topic"])
            TITLE_TOPIC_P.setdefault(c4sing(c4norm(e["title"].split(",")[0])), e["topic"])


def loadNetworks(exclude=()):
    nets = []
    for e in json.load(open(NETFILE)):
        u = unitOf(e["topic"])
        if u is None or e["topic"] in exclude:
            continue
        names = {c for c in e["concepts"] if c.split(":", 1)[0] in KEY_FAMS}
        names = {n for n in names if not DROP_RE.search(n.split(":", 1)[1])}
        if names:
            nets.append({"unit": u, "topic": e["topic"], "title": e["title"], "role": e["role"], "names": names,
                         "n": len(names)})
    index = defaultdict(list)
    for i, n in enumerate(nets):
        for name in n["names"]:
            index[name].append(i)
    # text block -> topics of the networks containing it (on the unfiltered concept lists)
    tb = defaultdict(set)
    for e in json.load(open(NETFILE)):
        for c in e["concepts"]:
            if c.split(":", 1)[0] in KEY_FAMS and c.endswith(('Explanatory', 'TextBlock')) and e["topic"].startswith("dis-") \
                    and e["topic"] not in exclude:
                tb[c].add(e["topic"])
    extra = os.environ.get("IFRS_EXTRA_TB")
    if extra:
        for name, topic in json.load(open(extra)).items():
            if topic and topic not in exclude:
                tb[name if ":" in name else "ifrs-full:" + name].add(topic)
    return nets, index, tb


# ---------- schemas and hrefs ----------
_schemaCache = {}


def stdSchema(url):
    """(targetNamespace, id->name) for a standard schema URL, read from the Arelle cache; None if not cached."""
    if url in _schemaCache:
        return _schemaCache[url]
    res = None
    u = urlparse(url)
    for scheme in (u.scheme, "https", "http"):
        p = f"{CACHE}/{scheme}/{u.netloc}{u.path}"
        if os.path.exists(p):
            ids, tns = {}, None
            for ev, el in etree.iterparse(p, events=("start", "end"), no_network=True, resolve_entities=False):
                if ev == "start":
                    if tns is None and el.get("targetNamespace"):
                        tns = el.get("targetNamespace")
                    continue
                if el.tag == XS + "element" and el.get("id") and el.get("name"):
                    ids[el.get("id")] = el.get("name")
                el.clear()
            res = (tns, ids)
            break
    _schemaCache[url] = res
    return res


def parseExtXsd(data):
    root = etree.fromstring(data, etree.XMLParser(huge_tree=True, no_network=True, resolve_entities=False))
    tns = root.get("targetNamespace")
    ids = {el.get("id"): el.get("name") for el in root.iter(XS + "element") if el.get("id") and el.get("name")}
    roles = {}
    for rt in root.iter(LINK + "roleType"):
        d = rt.find(LINK + "definition")
        roles[rt.get("roleURI")] = (d.text or "").strip() if d is not None else ""
    return tns, ids, roles, root


class Resolver:
    def __init__(self, extSchemas):
        self.ext = extSchemas  # basename -> (tns, ids)
        self.unresolved = 0

    def __call__(self, href, docBase=""):
        if "#" not in href:
            return None
        url, frag = href.rsplit("#", 1)
        if not url:  # same-document reference (linkbase embedded in the extension xsd)
            url = docBase
        host = urlparse(url).netloc.lower() if re.match(r"^https?://", url) else ""
        if not any(host.endswith(h) for h in STD_HOSTS):  # relative, or an absolute non-standard URL: extension
            base = os.path.basename(urlparse(url).path or url)
            if base in self.ext and frag in self.ext[base][1]:
                return (self.ext[base][0], self.ext[base][1][frag])
            self.unresolved += 1
            return None
        s = stdSchema(url)
        if s and s[0] and frag in s[1]:
            return (s[0], s[1][frag])
        m = STD_URL_RE.match(url)
        if m and "_" in frag:
            host = "fasb.org" if m.group(1) == "fasb.org" else "xbrl.sec.gov"
            return (f"http://{host}/{m.group(2)}/{m.group(3)}", frag.split("_", 1)[1])
        self.unresolved += 1
        return None


# ---------- facts ----------
def qn(text, nsmap):
    if not text:
        return None
    text = text.strip()
    if ":" in text:
        p, l = text.split(":", 1)
        return (nsmap.get(p), l)
    return (nsmap.get(None), text)


def parseContext(el):
    dims = []
    for m in el.iter(XBRLDI + "explicitMember", XBRLDI + "typedMember"):
        dims.append(qn(m.get("dimension"), m.nsmap))
    return tuple(dims)


def scanInline(fh, facts, ctx, d):
    inside = 0
    for ev, el in etree.iterparse(fh, events=("start", "end"), huge_tree=True, resolve_entities=False,
                                  no_network=True):
        t = el.tag
        keep = t in FACT_TAGS or t == XBRLI + "context"
        if ev == "start":
            inside += keep
            continue
        if t in FACT_TAGS:
            facts.append((qn(el.get("name"), el.nsmap), FACT_TAGS[t], el.get("contextRef"), d))
        elif t == XBRLI + "context":
            ctx[d][el.get("id")] = parseContext(el)
        inside -= keep
        if inside == 0:
            el.clear()
            parent = el.getparent()
            if parent is not None:
                while el.getprevious() is not None:
                    del parent[0]


def scanXml(fh, facts, ctx, d):
    root = etree.parse(fh, etree.XMLParser(huge_tree=True, resolve_entities=False, no_network=True)).getroot()
    for el in root:
        if isinstance(el.tag, str) and el.tag == XBRLI + "context":
            ctx[d][el.get("id")] = parseContext(el)
    for el in root.iter():
        if not isinstance(el.tag, str) or el is root or el.get("contextRef") is None:
            continue
        q = etree.QName(el)
        if q.namespace in NONITEM_NS:
            continue
        facts.append(((q.namespace, q.localname), 1 if el.get("unitRef") is not None else 0, el.get("contextRef"), d))


# ---------- sections ----------
def parseDefinition(defn):
    m = DEF_RE.match(defn or "")
    if not m:
        return "other", "", (defn or "").strip(), ""
    cat = m.group(2).capitalize()
    title = m.group(3)
    sub, reclass = "", ""
    m = SUFFIX_RE.search(title)
    if m:
        raw = re.sub(r"\s+", " ", m.group(1).lower())
        if raw.startswith("detail") or raw == "narrative":
            sub = "Details"
        elif raw.startswith("table"):
            sub = "Tables"
        elif raw.startswith("polic"):
            sub = "Policies"
        else:
            sub = "Parenthetical"
        if f"({raw})" not in ORIG_SUFFIX:
            reclass = re.sub(r"\d+", "N", raw)
        title = title[: m.start()].strip()
    if cat == "Disclosure" and not sub:
        sub = "Notes"
    return cat, sub, title, reclass


def titleType(title):
    t = title.lower()
    if "cash flow" in t:
        return "scf"
    if re.search(r"equity|stockholders|shareholders|partners['’]? ?capital|members['’]? ?capital", t):
        return "she"
    if "comprehensive" in t:
        return "soc"
    if re.search(r"balance sheet|financial position|financial condition", t):
        return "sfp"
    if re.search(r"operations|income|earnings|profit or loss|profit and loss", t):
        return "soi"
    return ""


def normTitle(title):
    return re.sub(r"\s+", " ", title.lower()).strip()


def group(form, hasMain):
    if not hasMain:
        return FEE
    for g, forms in GROUPS:
        if form in forms:
            return g
    return "other"


VARIANTS = {}


def scanFiling(row, sample):
    t0 = time.time()
    with zipfile.ZipFile(row["zip"]) as z:
        members = z.namelist()
        ext, roles, embedded = {}, {}, []
        for m in members:
            if m.lower().endswith(".xsd"):
                tns, ids, r, root = parseExtXsd(z.read(m))
                ext[os.path.basename(m)] = (tns, ids)
                for k, v in r.items():
                    roles.setdefault(k, v)
                if root.find(f".//{LINK}presentationLink") is not None:
                    embedded.append((os.path.basename(m), root))
        extNs = {v[0] for v in ext.values() if v[0]}
        resolve = Resolver(ext)
        roleLocs = defaultdict(set)

        def addLinks(it, docBase=""):
            for pl in it:
                r = pl.get(XL + "role")
                for loc in pl.iter(LINK + "loc"):
                    c = resolve(loc.get(XL + "href") or "", docBase)
                    if c:
                        roleLocs[r].add(c)
        pres = [m for m in members if m.lower().endswith("_pre.xml")]
        if not pres and not embedded:
            pres = [m for m in members if m.lower().endswith(".xml")]
        for m in pres:
            with z.open(m) as fh:
                for _, pl in etree.iterparse(fh, tag=LINK + "presentationLink", huge_tree=True, no_network=True,
                                             resolve_entities=False):
                    addLinks([pl])
                    pl.clear()
        for docBase, root in embedded:
            addLinks(root.iter(LINK + "presentationLink"), docBase)
        # facts
        docs = [x for x in row["docs"].split("|") if x]
        base = {os.path.basename(m): m for m in members}
        docs = [base.get(x, x) for x in docs]
        docs = [x for x in docs if x in members]
        facts, ctx = [], [{} for _ in docs]
        for d, m in enumerate(docs):
            with z.open(m) as fh:
                (scanInline if row["kind"] == "inline" else scanXml)(fh, facts, ctx, d)
    isCustom = (lambda ns: ns in extNs) if extNs else \
        (lambda ns: not any(urlparse(ns).netloc.lower().endswith(h) for h in STD_HOSTS))
    ffdN, ugN = [0] * len(docs), [0] * len(docs)
    for c, _, _, d in facts:
        if c and c[0]:
            if FFD_RE.match(c[0]):
                ffdN[d] += 1
            elif USGAAP_RE.match(c[0]):
                ugN[d] += 1
    mainDoc = [not (ffdN[d] and not ugN[d]) for d in range(len(docs))]
    hasMain = any(mainDoc) or not docs
    g = group(row["form"], hasMain)

    out = {k: 0 for k in INTCOLS}
    suffixReclass = Counter()
    ugPre = sum(1 for c, num, _, d in facts if num and mainDoc[d] and c and c[0] and USGAAP_RE.match(c[0]))
    ifPre = sum(1 for c, num, _, d in facts if num and mainDoc[d] and c and c[0] and IFRS_RE.match(c[0]))
    basis = "ifrs" if ifPre > ugPre else "us-gaap"
    secRows, noneTitles, bestUnits = [], [], Counter()
    base = {}  # role -> section facts independent of the network set
    notesTb = {v: {} for v in VARIANTS}
    for r, locs in roleLocs.items():
        defn = roles.get(r, "")
        cat, sub, title, reclass = parseDefinition(defn)
        if reclass and cat in ("Disclosure", "Statement"):
            suffixReclass[f"{cat[0]}:{reclass}"] += 1
        S = [c for c in locs if not DROP_RE.search(c[1] or "")]
        out["sections"] += 1
        if cat == "Document" or (S and all(c[0] and DEI_RE.match(c[0]) for c in S)):
            out["cover"] += 1
            continue
        if not S:
            out["empty"] += 1
            continue
        Sstd = {f"{fam}:{c[1]}" for c in S if c[0] for fam, rx in KEY_RES if rx.match(c[0])}
        base[r] = {"cat": cat, "sub": sub, "title": title, "nt": normTitle(title), "S": S, "Sstd": Sstd,
                   "tbNames": sorted(n for n in Sstd if n.endswith(("Explanatory", "TextBlock"))),
                   "defn": defn, "k": {"Statement": "stmt", "Disclosure": "disc", "Schedule": "sched"}.get(cat, "other")}
        out["scored"] += 1
        out[base[r]["k"]] += 1
        if cat == "Disclosure":
            out["notes" if sub == "Notes" else "td"] += 1
    notesTitles = {s["nt"] for s in base.values() if s["cat"] == "Disclosure" and s["sub"] == "Notes"}
    for s in base.values():
        if s["cat"] == "Disclosure" and s["sub"] != "Notes":
            s["parent"] = s["nt"] if s["nt"] in notesTitles else ""
            out["td_linked"] += bool(s["parent"])
            if not s["parent"]:  # addition to the method: "Debt - Notes due 2026 (Details)" -> "Debt"
                s["parentPrefix"] = next((p for p in sorted(notesTitles, key=len, reverse=True)
                                          if s["nt"].startswith(p + " - ") or s["nt"].startswith(p + " -")), "")
                out["td_linked_prefix"] += bool(s["parentPrefix"])
            else:
                out["td_linked_prefix"] += 1
        if s["cat"] == "Statement":
            s["tt"] = titleType(s["title"])
            out["stmt_titled"] += bool(s["tt"])
    graded = {}
    for v, (nets, index, tbTopics) in VARIANTS.items():
        P = "" if v == "a" else "b_"
        tbOf = {}
        for r, s in base.items():
            cnt = Counter()
            for name in s["Sstd"]:
                for i in index.get(name, ()):
                    cnt[i] += 1
            best, second, secondUnit = None, 0, ""
            if cnt:
                best = min(cnt, key=lambda i: (-cnt[i], nets[i]["n"], nets[i]["role"]))
                bu = nets[best]["unit"]
                others = [i for i in cnt if nets[i]["unit"] != bu]
                if others:
                    j = min(others, key=lambda i: (-cnt[i], nets[i]["n"], nets[i]["role"]))
                    second, secondUnit = cnt[j], nets[j]["unit"]
            ov = cnt[best] if best is not None else 0
            score = ov / len(s["S"])
            margin = (ov / second) if second else (math.inf if ov else 0)
            grade = "strong" if score >= 0.6 and margin >= 2 else "weak" if score >= 0.3 else "none"
            unit = nets[best]["unit"] if best is not None else ""
            tbs = set()
            if s["cat"] == "Disclosure" and s["sub"] == "Notes":
                for name in s["Sstd"]:
                    if name.endswith(('Explanatory', 'TextBlock')):
                        tbs |= tbTopics.get(name, set())
                tbOf.setdefault(s["nt"], tbs)
            graded[(v, r)] = {"grade": grade, "unit": unit, "best": best, "ov": ov, "score": score, "second": second,
                              "secondUnit": secondUnit, "margin": margin, "tbs": tbs}
        for r, s in base.items():
            G = graded[(v, r)]
            if s["cat"] == "Disclosure" and s["sub"] != "Notes" and s["parent"]:
                G["tbs"] = tbOf.get(s["parent"], set())
            k, grade, unit = s["k"], G["grade"], G["unit"]
            out[f"{P}{k}_{grade}"] += 1
            if v == "a" and unit:
                bestUnits[unit] += 1
            if s["cat"] == "Statement" and s["tt"]:
                out[f"{P}stmt_title_agree"] += s["tt"] == unit
                if grade == "strong":
                    out[f"{P}stmt_strong_titled"] += 1
                    out[f"{P}stmt_strong_title_agree"] += s["tt"] == unit
            if s["cat"] == "Disclosure":
                if s["sub"] == "Notes":
                    out[f"{P}notes_{grade}"] += 1
                    out[f"{P}notes_tb"] += bool(G["tbs"])
                if G["tbs"]:
                    out[f"{P}disc_tb"] += 1
                    out[f"{P}disc_tb_agree"] += unit in G["tbs"]
                    if grade == "strong":
                        out[f"{P}disc_strong_tb"] += 1
                        out[f"{P}disc_strong_tb_agree"] += unit in G["tbs"]
                if v == "a" and grade == "none" and True:
                    noneTitles.append(s["nt"].replace("\t", " "))
    # ---- variant C (on B): statements by title type or a statement best unit; Notes by B-strong or a text-block
    # topic; Tables/Details/Policies by own B-strong or inheritance from an aligned Notes parent (exact or prefix).
    # c4/c4s: unaligned disclosure sections whose normalized title equals a FASB dis network title (c4s: also
    # ignoring a trailing "s" on each word); reported only, not counted as aligned.
    cInfo, cTitles = {}, []
    srtUnits = Counter()
    for r, s in base.items():
        B = graded[("b", r)]
        al, route, unit = False, "", ""
        if s["cat"] == "Statement":
            if s.get("tt") and basis == "ifrs":
                al, route, unit = True, "title", s["tt"]
            elif s.get("tt"):
                route = "type-only"
            elif B["unit"] in STM_UNITS:
                al, route, unit = True, "unit", B["unit"]
        elif s["cat"] == "Disclosure" and s["sub"] == "Notes":
            if B["grade"] == "strong":
                al, route, unit = True, "strong", B["unit"]
            elif B["tbs"]:
                al, route, unit = True, "tb", sorted(B["tbs"])[0]
        elif s["cat"] in ("Schedule", "other") or s["cat"] == "Disclosure":
            if B["grade"] == "strong":
                al, route, unit = True, "strong", B["unit"]
        cInfo[r] = [al, route, unit, "", "", ""]
        if al and unit.startswith("dis-srt"):
            srtUnits[unit] += 1
            out["c_srt_aligned"] += 1
    for r, s in base.items():
        if s["cat"] == "Disclosure" and s["sub"] != "Notes" and not cInfo[r][0]:
            pt = s.get("parent") or s.get("parentPrefix")
            if pt:
                pr = next((q for q, t in base.items() if t["cat"] == "Disclosure" and t["sub"] == "Notes"
                           and t["nt"] == pt), None)
                if pr is not None and cInfo[pr][0]:
                    cInfo[r][:3] = [True, "inherited-exact" if s.get("parent") else "inherited-prefix", cInfo[pr][2]]
    for r, s in base.items():
        al, route = cInfo[r][0], cInfo[r][1]
        if s["cat"] == "Statement":
            if s["sub"] == "Parenthetical":
                out["c_paren"] += 1
                out["c_paren_aligned"] += al
                out["c_paren_type_only"] += route == "type-only"
            else:
                out["c_stmt"] += 1
                out["c_stmt_aligned"] += al
                out["c_stmt_by_title"] += route == "title"
                out["c_stmt_by_unit"] += route == "unit"
                out["c_stmt_type_only"] += route == "type-only"
        elif s["cat"] == "Disclosure":
            if s["sub"] == "Notes":
                out["c_notes"] += 1
                out["c_notes_aligned"] += al
                out["c_notes_by_strong"] += route == "strong"
                out["c_notes_by_tb"] += route == "tb"
            else:
                out["c_tdp"] += 1
                out["c_tdp_own"] += route == "strong"
                out["c_tdp_inherited"] += route.startswith("inherited")
                out["c_tdp_inherited_exact"] += route == "inherited-exact"
                out["c_tdp_inherited_prefix"] += route == "inherited-prefix"
            if al:
                out["c_disc_aligned"] += 1
            else:
                out["c_disc_unaligned"] += 1
                t4 = c4norm(s["title"])
                cInfo[r][3] = TITLE_TOPIC.get(t4, "")
                cInfo[r][4] = TITLE_TOPIC_S.get(c4sing(t4), "")
                cInfo[r][5] = TITLE_TOPIC_P.get(c4sing(t4), "")
                out["c_c4p"] += bool(cInfo[r][5])
                out["c_c4"] += bool(cInfo[r][3])
                out["c_c4s"] += bool(cInfo[r][4])
                if True:
                    cTitles.append(s["nt"].replace("\t", " "))
        elif s["cat"] == "Schedule":
            out["c_sched_aligned"] += al
        else:
            out["c_other_aligned"] += al
    if sample:
        netsA, netsB = VARIANTS["a"][0], VARIANTS["b"][0]
        for r, s in base.items():
            A, B = graded[("a", r)], graded[("b", r)]
            fm = lambda m: "inf" if m == math.inf else round(m, 3)
            secRows.append({"accession": row["accession"], "form": row["form"], "group": g, "role": r,
                            "definition": s["defn"].replace("\n", " "), "category": s["cat"], "subtype": s["sub"],
                            "nS": len(s["S"]), "nStd": len(s["Sstd"]), "best_unit": A["unit"],
                            "best_network": netsA[A["best"]]["title"] if A["best"] is not None else "",
                            "overlap": A["ov"], "score": round(A["score"], 4), "second_unit": A["secondUnit"],
                            "second_overlap": A["second"], "margin": fm(A["margin"]), "grade": A["grade"],
                            "title_type": s.get("tt", ""), "tb_topics": "|".join(sorted(A["tbs"])),
                            "parent": s.get("parent", ""), "parent_prefix": s.get("parentPrefix", ""),
                            "nt": s["nt"], "tb_names": "|".join(s["tbNames"]),
                            "split": int(hashlib.sha1(row["accession"].encode()).hexdigest(), 16) % 2,
                            "b_best_unit": B["unit"], "b_overlap": B["ov"], "b_second_unit": B["secondUnit"],
                            "b_second_overlap": B["second"], "b_margin": fm(B["margin"]), "b_grade": B["grade"],
                            "b_tb_topics": "|".join(sorted(B["tbs"])), "c_aligned": int(cInfo[r][0]),
                            "c_route": cInfo[r][1], "c_unit": cInfo[r][2], "c4_topic": cInfo[r][3],
                            "c4s_topic": cInfo[r][4], "c4p_topic": cInfo[r][5]})
    # facts -> sections
    conceptRoles = defaultdict(list)
    for r, locs in roleLocs.items():
        for c in locs:
            conceptRoles[c].append(r)
    strongA = {r for r in base if graded[("a", r)]["grade"] == "strong"}
    strongB = {r for r in base if graded[("b", r)]["grade"] == "strong"}
    alignedC = {r for r in base if cInfo[r][0]}
    for c, num, cref, d in facts:
        if not num or not mainDoc[d] or not c:
            continue
        out["numeric"] += 1
        cust = bool(c[0]) and isCustom(c[0])
        out["custom_numeric"] += cust
        if c[0] and USGAAP_RE.match(c[0]):
            out["usgaap_numeric"] += 1
        elif c[0] and IFRS_RE.match(c[0]):
            out["ifrs_numeric"] += 1
        dims = ctx[d].get(cref)
        if dims is None:
            for cx in ctx:
                if cref in cx:
                    dims = cx[cref]
                    break
        dims = dims or ()
        inAny = inA = inB = inC = False
        for r in conceptRoles.get(c, ()):
            locs = roleLocs[r]
            if all(x in locs for x in dims):
                inAny = True
                inA = inA or r in strongA
                inB = inB or r in strongB
                inC = inC or r in alignedC
                if inA and inB and inC:
                    break
        out["num_in_none"] += not inAny
        out["num_in_strong"] += inA
        out["custom_num_in_strong"] += inA and cust
        out["b_num_in_strong"] += inB
        out["b_custom_num_in_strong"] += inB and cust
        out["c_num_in_aligned"] += inC
        out["c_custom_num_in_aligned"] += inC and cust
        out["c_num_in_own"] += inB
        out["c_custom_num_in_own"] += inB and cust
    ifrsNames, ifrsYears = set(), set()
    for c, num, _, d in facts:
        if c and c[0] and mainDoc[d]:
            mm = IFRSFULL_RE.match(c[0])
            if mm:
                ifrsNames.add(c[1])
                ifrsYears.add(mm.group(1))
    out["ifrs_concepts"] = len(ifrsNames)
    out["ifrs_concepts_not2025"] = sum(1 for n in ifrsNames if n not in IFRS2025)
    res = {"accession": row["accession"], "cik": row["cik"], "form": row["form"], "filingDate": row["filingDate"],
           "kind": row["kind"], "group": g, "basis": basis, **out, "unresolved_locs": resolve.unresolved,
           "best_units": ";".join(f"{u}:{n}" for u, n in bestUnits.most_common()),
           "suffix_reclass": ";".join(f"{k}:{n}" for k, n in sorted(suffixReclass.items())),
           "c_srt_units": ";".join(f"{u}:{n}" for u, n in srtUnits.most_common()),
           "ifrs_years": "|".join(sorted(ifrsYears)),
           "secs": round(time.time() - t0, 3), "error": ""}
    return res, secRows, noneTitles, cTitles


def main():
    feed, outdir, shard, nshards = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
    os.makedirs(outdir, exist_ok=True)
    VARIANTS["a"] = loadNetworks()
    VARIANTS["b"] = loadNetworks(exclude=("dis-ifrs800500",))
    loadTitles()
    for _, el in etree.iterparse(os.environ.get("IFRS_COR_XSD", os.path.join(HERE, "ifrs", "full_ifrs-cor_2025-03-27.xsd")), tag=XS + "element"):
        if el.get("name"):
            IFRS2025.add(el.get("name"))
        el.clear()
    donePath = f"{outdir}/done-{shard}.txt"
    done = set(open(donePath).read().split()) if os.path.exists(donePath) else set()
    paths = {k: f"{outdir}/{k}-{shard}.csv" for k in ("filings", "sections")}
    new = {k: not os.path.exists(p) for k, p in paths.items()}
    with open(feed, newline="", encoding="utf-8") as fh, open(paths["filings"], "a", newline="") as ff, \
            open(paths["sections"], "a", newline="") as sf, open(f"{outdir}/nonetitles-{shard}.tsv", "a") as nf, \
            open(f"{outdir}/ctitles-{shard}.tsv", "a") as cf, \
            open(donePath, "a") as df:
        fw, sw = csv.DictWriter(ff, fieldnames=COLS), csv.DictWriter(sf, fieldnames=SECTION_COLS)
        if new["filings"]:
            fw.writeheader()
        if new["sections"]:
            sw.writeheader()
        for i, row in enumerate(csv.DictReader(fh, delimiter="\t")):
            if limit is not None and i >= limit:
                break
            if i % nshards != shard or row["accession"] in done or not row["zip"] or row["kind"] == "none":
                continue
            sample = os.environ.get("DUMP_ALL") == "1" or \
                int(hashlib.sha1(row["accession"].encode()).hexdigest(), 16) % 20 == 0
            t0 = time.time()
            try:
                res, secRows, noneTitles, cTitles = scanFiling(row, sample)
            except Exception as e:
                res = {k: "" for k in COLS} | {"accession": row["accession"], "cik": row["cik"], "form": row["form"],
                       "filingDate": row["filingDate"], "kind": row["kind"], "secs": round(time.time() - t0, 3),
                       "error": f"{type(e).__name__}: {e}"[:300]}
                secRows, noneTitles, cTitles = [], [], []
            fw.writerow(res)
            sw.writerows(secRows)
            for t in noneTitles:
                nf.write(f"{row['accession']}\t{res['group']}\t{t}\n")
            for t in cTitles:
                cf.write(f"{row['accession']}\t{res['group']}\t{t}\n")
            ff.flush(); sf.flush(); nf.flush(); cf.flush()
            df.write(row["accession"] + "\n")
            df.flush()


if __name__ == "__main__":
    main()
