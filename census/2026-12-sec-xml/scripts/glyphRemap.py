#!/usr/bin/env python3
"""Rebuild the Unicode maps a PDF leaves out, by matching glyph outlines against installed fonts.

  glyphRemap.py IN.pdf OUT.pdf --fonts DIR [DIR ...]

Some PDF producers embed TrueType fonts as Identity-H CID fonts with no ToUnicode map, no cmap table
and no glyph names. A text extractor then sees glyph numbers only, and the text, digits included,
comes out as a letter substitution and control characters. The outlines are intact, though: a
subset keeps each glyph's contours as they are in the original font. This script hashes every drawn
glyph of such a font and looks the hash up among the glyphs of the fonts in --fonts (each font's own
cmap gives the character), picking the reference font that matches most glyphs and, on a tie, the one
with the embedded font's name. Empty glyphs with the reference font's space width map to a space. The
rebuilt maps are written into a copy of the PDF as ToUnicode streams; nothing else changes.

Only fonts already on the machine are read, and only to compute the match: no font is copied into
the output beyond what the PDF already embedded. Matching is exact, so a reference font must be the
same version as the embedded one; glyphs redrawn between versions stay unmatched. Type 3 fonts (glyphs
drawn as PDF procedures) and CFF fonts are left as they are.
"""
import argparse, glob, io, logging, os, re

from fontTools.ttLib import TTFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, StreamObject

logging.getLogger("fontTools").setLevel(logging.ERROR)
SUBSET = re.compile(r"^[A-Z]{6}\+")


def outlineKeys(font):
    """{glyph name: hash of its outline}; composite glyphs hash their components' outlines."""
    glyf, memo = font["glyf"], {}

    def key(name):
        if name not in memo:
            g = glyf[name]
            if g.isComposite():
                k = ("C",) + tuple((key(c.glyphName), c.x, c.y, tuple(map(tuple, getattr(c, "transform", ((1, 0), (0, 1))))))
                                   for c in g.components)
            elif g.numberOfContours == 0:
                k = ("E", name)  # an empty glyph never matches by outline
            else:
                coords, ends, flags = g.getCoordinates(glyf)
                k = ("S", tuple(ends), tuple(coords), tuple(f & 1 for f in flags))
            memo[name] = hash(k)
        return memo[name]

    return {n: key(n) for n in font.getGlyphOrder()}


def drawn(font, name):
    return font["glyf"][name].numberOfContours != 0


class References:
    """Installed fonts, read lazily: only files whose name starts like a family the PDF uses."""

    def __init__(self, dirs):
        self.files = [p for d in dirs for p in sorted(glob.glob(os.path.join(d, "*")))
                      if p.lower().endswith((".ttf", ".otf", ".ttc"))]
        self.loaded = {}

    def candidates(self, family):
        stem = re.sub(r"[^a-z]", "", family.lower())[:5]
        for p in self.files:
            if stem and stem in re.sub(r"[^a-z]", "", os.path.basename(p).lower()):
                if p not in self.loaded:
                    self.loaded[p] = self.read(p)
                if self.loaded[p]:
                    yield self.loaded[p]

    @staticmethod
    def read(path):
        try:
            font = TTFont(path, fontNumber=0)
        except Exception:
            return None
        cmap = font.getBestCmap() if "cmap" in font else None
        if "glyf" not in font or not cmap:
            return None
        keys = outlineKeys(font)
        byOutline = {}
        for cp, name in sorted(cmap.items(), reverse=True):  # the lowest code point wins
            if drawn(font, name) and cp > 0x1F:
                byOutline[keys[name]] = cp
        space = font["hmtx"][cmap[0x20]][0] if 0x20 in cmap else None
        return (font["name"].getDebugName(6) or os.path.basename(path)).replace(" ", ""), byOutline, space


def utf16(cp):
    if cp < 0x10000:
        return f"{cp:04X}"
    cp -= 0x10000
    return f"{0xD800 + (cp >> 10):04X}{0xDC00 + (cp & 0x3FF):04X}"


def toUnicodeStream(pairs):
    chunks = [pairs[i:i + 100] for i in range(0, len(pairs), 100)]
    body = "\n".join(f"{len(c)} beginbfchar\n" + "\n".join(f"<{cid:04X}> <{utf16(cp)}>" for cid, cp in c)
                     + "\nendbfchar" for c in chunks)
    s = ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
         "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
         "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
         "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
         f"{body}\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n")
    stream = StreamObject()
    stream.set_data(s.encode("ascii"))
    return stream


def cidsByGid(descendant, numGlyphs):
    """{glyph id: CID} from the CIDToGIDMap (Identity, or a stream of 2-byte glyph ids by CID)."""
    m = descendant.get("/CIDToGIDMap")
    if m is None or m == "/Identity":
        return {g: g for g in range(numGlyphs)}
    data = m.get_object().get_data()
    out = {}
    for cid in range(len(data) // 2):
        out.setdefault(int.from_bytes(data[2 * cid:2 * cid + 2], "big"), cid)
    return out


def repair(src, dst, references):
    """Write dst with rebuilt ToUnicode maps; return one dict per font that lacked one."""
    writer = PdfWriter(clone_from=src)
    report, seen = [], set()
    for page in writer.pages:
        fonts = (page.get("/Resources") or {}).get("/Font") or {}
        for ref in fonts.values():
            f = ref.get_object()
            if id(f) in seen or f.get("/Subtype") != "/Type0" or "/ToUnicode" in f:
                continue
            seen.add(id(f))
            base = SUBSET.sub("", str(f.get("/BaseFont", "/"))[1:])
            descendant = f["/DescendantFonts"][0].get_object()
            descriptor = descendant["/FontDescriptor"].get_object()
            if "/FontFile2" not in descriptor:
                report.append({"font": base, "result": "not TrueType", "drawn": 0, "matched": 0})
                continue
            font = TTFont(io.BytesIO(descriptor["/FontFile2"].get_object().get_data()))
            order, keys = font.getGlyphOrder(), outlineKeys(font)
            glyphs = [(gid, n) for gid, n in enumerate(order) if gid and drawn(font, n)]
            best, bestScore = None, -1
            for name, byOutline, space in references.candidates(base.split("-")[0].split(",")[0]):
                score = sum(keys[n] in byOutline for _, n in glyphs) + (0.5 if name.lower() == base.lower() else 0)
                if score > bestScore:
                    best, bestScore = (name, byOutline, space), score
            if not best:
                report.append({"font": base, "result": "no reference font", "drawn": len(glyphs), "matched": 0})
                continue
            name, byOutline, space = best
            cid = cidsByGid(descendant, len(order))
            pairs = {cid[gid]: byOutline[keys[n]] for gid, n in glyphs if keys[n] in byOutline and gid in cid}
            matched = len(pairs)
            for gid, n in enumerate(order):
                if gid and gid in cid and not drawn(font, n) and font["hmtx"][n][0] == space:
                    pairs[cid[gid]] = 0x20
            f[NameObject("/ToUnicode")] = writer._add_object(toUnicodeStream(sorted(pairs.items())))
            report.append({"font": base, "result": f"matched against {name}", "drawn": len(glyphs), "matched": matched})
    writer.write(dst)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--fonts", nargs="+", required=True, help="folders of installed fonts to match against")
    a = ap.parse_args()
    for r in repair(a.src, a.dst, References(a.fonts)):
        print(f"{r['font']}: {r['matched']} of {r['drawn']} drawn glyphs, {r['result']}")


if __name__ == "__main__":
    main()
