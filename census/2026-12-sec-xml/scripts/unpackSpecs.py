#!/usr/bin/env python3
"""Unpack each technical-specification ZIP listed in a fetchList.py manifest into OUT/<zip name>/,
unpacking ZIPs inside it too (several specifications nest their schemas and samples in inner ZIPs whose
names contain spaces). Paths that would land outside the target folder are skipped.

  unpackSpecs.py fetch-manifest.tsv OUT [--cache-root-from /Users/me --cache-root-to /Volumes/me]

The optional root rewrite lets the manifest written on one machine be read over a network mount.
"""
import io, os, sys, zipfile
def extract(zf, dest, depth=0):
    for info in zf.infolist():
        name = info.filename
        if name.endswith("/") or name.startswith("__MACOSX"): continue
        target = os.path.realpath(os.path.join(dest, name))
        if not target.startswith(os.path.realpath(dest) + os.sep): continue  # path traversal guard
        data = zf.read(info)
        if name.lower().endswith(".zip") and depth < 3:
            sub = os.path.splitext(target)[0]
            os.makedirs(sub, exist_ok=True)
            extract(zipfile.ZipFile(io.BytesIO(data)), sub, depth + 1)
        else:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            open(target, "wb").write(data)
args = sys.argv[1:]
manifest, out = args[0], args[1]
rootFrom = args[args.index("--cache-root-from") + 1] if "--cache-root-from" in args else None
rootTo = args[args.index("--cache-root-to") + 1] if "--cache-root-to" in args else None
for line in list(open(manifest))[1:]:
    p = line.rstrip("\n").split("\t")
    if not p[0].endswith(".zip"): continue
    z = p[4].replace(rootFrom, rootTo, 1) if rootFrom and rootTo else p[4]
    n = os.path.basename(z)[:-4]
    d = os.path.join(out, n); os.makedirs(d, exist_ok=True)
    extract(zipfile.ZipFile(z), d)
    xs = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith(".xsd")]
    print(f"{n}\txsd={len(xs)}")
