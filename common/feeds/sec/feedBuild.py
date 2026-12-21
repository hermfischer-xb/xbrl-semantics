#!/usr/bin/env python3
"""Build the census feed index from the SEC's public monthly XBRL RSS feeds.

    feedBuild.py OUT.tsv FIRST_MONTH LAST_MONTH --cache DIR [--download --user-agent "Name email"]

The feeds are https://www.sec.gov/Archives/edgar/monthly/xbrlrss-YYYY-MM.xml. Each <item> is one
filing with its XBRL documents and an enclosure (the filing's XBRL zip). An accession listed in more
than one month is kept at its first month.

Files are kept in a local mirror that follows the URL path:
    DIR/https/www.sec.gov/Archives/edgar/monthly/xbrlrss-2024-01.xml
    DIR/https/www.sec.gov/Archives/edgar/data/<cik>/<acc>/<acc>-xbrl.zip
(the same layout as Arelle's web cache, so an existing Arelle cache can be used as DIR).
Without --download nothing is fetched: missing feeds are an error and missing zips leave the zip
column empty. With --download, missing feeds and zips are fetched politely: the SEC asks automated
clients to declare a User-Agent with a contact and to stay under 10 requests a second
(https://www.sec.gov/os/accessing-edgar-data); this script waits --delay seconds (default 0.15)
between requests.

Output columns (tab-separated), as read by the census scanners:
    accession month form cik filingDate period fiscalYearEnd kind docs zip company
    kind = inline (inline XBRL documents listed), xml (an EX-101.INS instance), none
    docs = the inline documents, or the instance, joined by "|"
"""
import argparse, csv, os, sys, time, urllib.request
from xml.etree import ElementTree as ET

SEC = "https://www.sec.gov/Archives/edgar/monthly/xbrlrss-%s.xml"
NS = "{https://www.sec.gov/Archives/edgar}"
COLS = ["accession", "month", "form", "cik", "filingDate", "period", "fiscalYearEnd", "kind", "docs", "zip", "company"]


def monthRange(first, last):
    y, m = map(int, first.split("-"))
    while "%04d-%02d" % (y, m) <= last:
        yield "%04d-%02d" % (y, m)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def localPath(cache, url):
    return os.path.join(cache, url.replace("://", "/", 1))


class Fetcher:
    def __init__(self, userAgent, delay):
        self.userAgent, self.delay, self.last = userAgent, delay, 0.0

    def get(self, url, path):
        wait = self.last + self.delay - time.time()
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": self.userAgent, "Accept-Encoding": "identity"})
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                fh.write(b)
        os.replace(tmp, path)
        self.last = time.time()


def isoDate(mdY):          # feed filingDate is MM/DD/YYYY
    return "%s-%s-%s" % (mdY[6:10], mdY[0:2], mdY[3:5]) if len(mdY) == 10 else mdY


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("first")
    ap.add_argument("last")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--user-agent", default="")
    ap.add_argument("--delay", type=float, default=0.15)
    a = ap.parse_args()
    if a.download and "@" not in a.user_agent:
        sys.exit("--download needs --user-agent \"Your Name your@email\" (SEC fair-access policy)")
    fetch = Fetcher(a.user_agent, a.delay) if a.download else None

    seen, rows, repeats = set(), [], 0
    for mo in monthRange(a.first, a.last):
        url = SEC % mo
        path = localPath(a.cache, url)
        if not os.path.exists(path):
            if not fetch:
                sys.exit("missing feed %s (use --download)" % path)
            fetch.get(url, path)
        for _, item in ET.iterparse(path):
            if item.tag != "item":
                continue
            f = item.find(NS + "xbrlFiling")
            text = lambda t: (f.findtext(NS + t) or "").strip()
            acc = text("accessionNumber")
            if acc in seen:
                repeats += 1
                item.clear()
                continue
            seen.add(acc)
            files = f.findall("%sxbrlFiles/%sxbrlFile" % (NS, NS))
            inline = [x.get(NS + "file") for x in files if x.get(NS + "inlineXBRL") == "true"]
            instance = [x.get(NS + "file") for x in files if (x.get(NS + "type") or "").upper() == "EX-101.INS"]
            enc = item.find("enclosure")
            zipUrl = enc.get("url") if enc is not None else ""
            zipPath = localPath(a.cache, zipUrl) if zipUrl else ""
            if zipPath and not os.path.exists(zipPath) and fetch and (inline or instance):
                try:
                    fetch.get(zipUrl, zipPath)
                except Exception as e:       # keep going; the row just has no zip
                    print("zip not fetched", acc, e, file=sys.stderr)
            p = text("period")
            rows.append({"accession": acc, "month": mo, "form": text("formType"), "cik": text("cikNumber").lstrip("0"),
                         "filingDate": isoDate(text("filingDate")),
                         "period": "%s-%s-%s" % (p[0:4], p[4:6], p[6:8]) if len(p) == 8 else p,
                         "fiscalYearEnd": text("fiscalYearEnd"),
                         "kind": "inline" if inline else ("xml" if instance else "none"),
                         "docs": "|".join(inline or instance),
                         "zip": zipPath if zipPath and os.path.exists(zipPath) else "",
                         "company": text("companyName")})
            item.clear()
        print(mo, len(rows), "accessions so far", file=sys.stderr)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    kinds = {k: sum(r["kind"] == k for r in rows) for k in ("inline", "xml", "none")}
    print("%d accessions (%d repeats across months dropped); no zip %d; kinds %s"
          % (len(rows), repeats, sum(not r["zip"] for r in rows), kinds))


if __name__ == "__main__":
    main()
