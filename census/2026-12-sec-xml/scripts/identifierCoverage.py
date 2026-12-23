#!/usr/bin/env python3
"""Stage 3c: how often holdings in the SEC's N-PORT, 13F and N-MFP data sets carry a usable identifier.

  identifierCoverage.py OUT.csv --nport NPORT.zip --f13 FORM13F.zip --nmfp NMFP.zip

For each holding row, each identifier is classed as valid (its check digit or format holds), none (a
placeholder saying there is none: N/A, N.A., NONE, 999999999, 000000000), invalid (filled but failing the
check) or empty:
  LEI   ISO 17442: 20 characters A-Z/0-9, the whole as a number mod 97 = 1
  CUSIP 9 characters, the 9th a check digit over the first 8
  ISIN  12 characters, two letters, nine alphanumerics, a Luhn check digit
  FIGI  12 characters, third character G, no vowels (format only)
  ticker and other identifiers: filled or empty
N-PORT holdings get their ISIN, ticker and other identifiers from the IDENTIFIERS table (by HOLDING_ID);
the LEI and CUSIP columns are the issuer's. Results are given overall and, for N-PORT, by asset category.

Writes OUT.csv: data_set, slice, holdings, then for each identifier valid / none / invalid counts, and
any_valid (a valid LEI, CUSIP, ISIN or FIGI). 13F rows are also sliced by whether PUTCALL is filled
(option positions).
"""
import argparse, collections, csv, io, re, zipfile

csv.field_size_limit(1 << 30)
ALNUM = re.compile(r"^[A-Z0-9]+$")
NONE_VALUES = {"N/A", "N.A.", "NA", "NONE", "999999999", "000000000"}


def charValue(c):
    return int(c) if c.isdigit() else ord(c) - 55  # A=10 ... Z=35


def validLei(s):
    if len(s) != 20 or not ALNUM.match(s):
        return False
    return int("".join(str(charValue(c)) for c in s)) % 97 == 1


def validCusip(s):
    if len(s) != 9 or not re.match(r"^[A-Z0-9*@#]{8}[0-9]$", s):
        return False
    total = 0
    for i, c in enumerate(s[:8]):
        v = int(c) if c.isdigit() else (ord(c) - 55 if c.isalpha() else {"*": 36, "@": 37, "#": 38}[c])
        if i % 2 == 1:
            v *= 2
        total += v // 10 + v % 10
    return (10 - total % 10) % 10 == int(s[8])


def luhn(digits):
    total, double = 0, False
    for d in reversed(digits):
        n = int(d)
        if double:
            n *= 2
            n = n - 9 if n > 9 else n
        total += n
        double = not double
    return total % 10 == 0


def validIsin(s):
    if not re.match(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$", s):
        return False
    return luhn("".join(str(charValue(c)) for c in s))


def validFigi(s):
    return bool(re.match(r"^[B-DF-HJ-NP-TV-Z0-9]{2}G[B-DF-HJ-NP-TV-Z0-9]{8}[0-9]$", s))


CHECKS = {"LEI": validLei, "CUSIP": validCusip, "ISIN": validIsin, "FIGI": validFigi}
KINDS = ["LEI", "CUSIP", "ISIN", "FIGI", "ticker", "other"]
STATES = ("valid", "none", "invalid")


def classify(kind, v):
    v = (v or "").strip().upper()
    if not v:
        return "empty"
    if v in NONE_VALUES:
        return "none"
    if kind in CHECKS:
        return "valid" if CHECKS[kind](v) else "invalid"
    return "valid"


def reader(zf, name):
    member = next(n for n in zf.namelist() if n.split("/")[-1].upper() == name.upper())
    return csv.DictReader(io.TextIOWrapper(zf.open(member), encoding="utf-8", errors="replace", newline=""),
                          delimiter="\t", quoting=csv.QUOTE_NONE)


class Tally:
    def __init__(self):
        self.n = 0
        self.c = collections.Counter()

    def add(self, ids):
        self.n += 1
        anyValid = False
        for k in KINDS:
            st = ids.get(k, "empty")
            self.c[(k, st)] += 1
            anyValid |= st == "valid" and k in CHECKS
        self.c["any_valid"] += anyValid

    def row(self, ds, sl):
        return [ds, sl, self.n] + [self.c[(k, s)] for k in KINDS for s in STATES] + [self.c["any_valid"]]


def best(a, b):
    order = {"valid": 3, "invalid": 2, "none": 1, "empty": 0}
    return a if order[a] >= order[b] else b


def nport(path, out):
    zf = zipfile.ZipFile(path)
    extra = {}  # HOLDING_ID -> {kind: status}; several identifier rows per holding keep the best status
    for r in reader(zf, "IDENTIFIERS.tsv"):
        d = extra.setdefault(r["HOLDING_ID"], {})
        for k, col in (("ISIN", "IDENTIFIER_ISIN"), ("ticker", "IDENTIFIER_TICKER"), ("other", "OTHER_IDENTIFIER")):
            d[k] = best(classify(k, r.get(col)), d.get(k, "empty"))
    total, byCat = Tally(), collections.defaultdict(Tally)
    for r in reader(zf, "FUND_REPORTED_HOLDING.tsv"):
        ids = dict(extra.get(r["HOLDING_ID"], {}))
        ids["LEI"] = classify("LEI", r.get("ISSUER_LEI"))
        ids["CUSIP"] = classify("CUSIP", r.get("ISSUER_CUSIP"))
        total.add(ids)
        byCat[r.get("ASSET_CAT") or "(none)"].add(ids)
    out.append(total.row("N-PORT", "all holdings"))
    for cat, t in sorted(byCat.items(), key=lambda x: -x[1].n):
        out.append(t.row("N-PORT", f"ASSET_CAT={cat}"))


def f13(path, out):
    zf = zipfile.ZipFile(path)
    t, opt, plain = Tally(), Tally(), Tally()
    for r in reader(zf, "INFOTABLE.tsv"):
        ids = {"CUSIP": classify("CUSIP", r.get("CUSIP")), "FIGI": classify("FIGI", r.get("FIGI"))}
        t.add(ids)
        (opt if (r.get("PUTCALL") or "").strip() else plain).add(ids)
    out.append(t.row("13F", "all information-table rows"))
    out.append(plain.row("13F", "PUTCALL empty"))
    out.append(opt.row("13F", "PUTCALL filled (options)"))


def nmfp(path, out):
    zf = zipfile.ZipFile(path)
    t = Tally()
    for r in reader(zf, "NMFP_SCHPORTFOLIOSECURITIES.tsv"):
        t.add({"LEI": classify("LEI", r.get("LEI")), "CUSIP": classify("CUSIP", r.get("CUSIP_NUMBER")),
               "ISIN": classify("ISIN", r.get("ISIN")), "other": classify("other", r.get("OTHERUNIQUEID"))})
    out.append(t.row("N-MFP", "all portfolio securities"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--nport"); ap.add_argument("--f13"); ap.add_argument("--nmfp")
    a = ap.parse_args()
    rows = []
    if a.f13: f13(a.f13, rows)
    if a.nmfp: nmfp(a.nmfp, rows)
    if a.nport: nport(a.nport, rows)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["data_set", "slice", "holdings"] + [f"{k}_{s}" for k in KINDS for s in STATES]
                   + ["any_valid_lei_cusip_isin_figi"])
        w.writerows(rows)
    for r in rows[:6]:
        print(r)


if __name__ == "__main__":
    main()
