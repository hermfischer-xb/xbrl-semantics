#!/usr/bin/env python3
"""Fetch a list of SEC URLs into an Arelle-style cache folder, politely, and write a manifest.

  SEC_UA="Name contact@example.com" fetchList.py URLS.txt --cache DIR [--manifest OUT.tsv] [--rate 2]

URLS.txt has one URL per line (blank lines and # comments ignored). Each file is saved at
DIR/<scheme>/<host>/<path>, the layout Arelle's web cache uses, so later tools can read it offline.
Files already present are skipped. SEC's fair-access policy asks automated clients to declare a
User-Agent with a contact and stay under 10 requests a second; the default here is 2 a second.
Responses sent gzip-encoded are decompressed before saving. 429 and 5xx responses and timeouts are
retried with Retry-After or 1, 2, 4, 8 s backoff. The manifest lists url, status, bytes, sha256, path.
"""
import argparse, gzip, hashlib, os, ssl, sys, time, urllib.error, urllib.request

try:  # the macOS framework Python has no CA bundle; use the system store plus certifi when available
    import certifi, truststore
    _context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    _context.load_verify_locations(cafile=certifi.where())
except ImportError:
    _context = ssl.create_default_context()
_opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_context))
RETRY_STATUS = {429, 500, 502, 503, 504}


def cachePath(cache, url):
    return os.path.join(cache, url.replace("://", "/", 1))


def fetch(url, ua, retries=4):
    """Return (status, bytes or None)."""
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"})
        try:
            with _opener.open(req, timeout=120) as resp:
                data = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    data = gzip.decompress(data)
                return resp.status, data
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS or attempt == retries:
                return e.code, None
            after = e.headers.get("Retry-After", "")
            time.sleep(float(after) if after.strip().isdigit() else 2 ** attempt)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == retries:
                return f"error: {e}", None
            time.sleep(2 ** attempt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--manifest", default="fetch-manifest.tsv")
    ap.add_argument("--rate", type=float, default=2.0, help="requests per second (max 10 by SEC policy)")
    a = ap.parse_args()
    ua = os.environ.get("SEC_UA", "")
    if "@" not in ua:
        sys.exit('set SEC_UA to the declared User-Agent, "Name contact@example.com" (SEC fair-access policy)')
    urls = [ln.strip() for ln in open(a.urls) if ln.strip() and not ln.lstrip().startswith("#")]
    gap = 1.0 / min(a.rate, 10.0)
    failures = 0
    with open(a.manifest, "w") as man:
        man.write("url\tstatus\tbytes\tsha256\tpath\n")
        for i, url in enumerate(urls, 1):
            path = cachePath(a.cache, url)
            if os.path.exists(path):
                data, status = open(path, "rb").read(), "cached"
            else:
                time.sleep(gap)
                status, data = fetch(url, ua)
                if data is not None:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path + ".part", "wb") as f:
                        f.write(data)
                    os.replace(path + ".part", path)
            if data is None:
                failures += 1
                man.write(f"{url}\t{status}\t\t\t\n")
            else:
                man.write(f"{url}\t{status}\t{len(data)}\t{hashlib.sha256(data).hexdigest()}\t{path}\n")
            man.flush()
            print(f"[{i}/{len(urls)}] {status} {url}", flush=True)
    print(f"done: {len(urls)} urls, {failures} failed; manifest {a.manifest}")


if __name__ == "__main__":
    main()
