#!/usr/bin/env python3
"""Run the demonstration queries locally, without Neptune, and save their results.

    runQueries.py nquads/ queries/ results/

Loads every .nq file into an rdflib Dataset whose default graph is the union of the named graphs,
which is how Amazon Neptune answers a SPARQL query that names no graph. Needs `pip install rdflib`.
"""
import csv, glob, os, sys
from rdflib import Dataset


def main():
    nqDir, qDir, outDir = sys.argv[1:4]
    ds = Dataset(default_union=True)
    for f in sorted(glob.glob(os.path.join(nqDir, "*.nq"))):
        ds.parse(f, format="nquads")
    print("loaded %d quads in %d named graphs" % (len(ds), len(list(ds.graphs())) - 1))
    os.makedirs(outDir, exist_ok=True)
    for q in sorted(glob.glob(os.path.join(qDir, "*.rq"))):
        res = ds.query(open(q, encoding="utf-8").read())
        name = os.path.splitext(os.path.basename(q))[0]
        rows = [[("" if v is None else str(v)) for v in r] for r in res]
        with open(os.path.join(outDir, name + ".csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow([str(v) for v in res.vars])
            w.writerows(rows)
        print("\n== %s: %d rows" % (name, len(rows)))
        for r in rows[:40]:
            print("  " + " | ".join(x[:70] for x in r))


if __name__ == "__main__":
    main()
