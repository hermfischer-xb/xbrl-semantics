#!/usr/bin/env python3
"""Stage 3a: how often each field is filled in the SEC's structured data sets for XML forms.

  dataSetFillRates.py OUT_DIR ZIP [ZIP ...]

Each data-set ZIP holds tab-separated tables with a header row. For every table and column this writes
the row count and the share of rows where the value is not empty (empty strings and the bare
placeholders in PLACEHOLDERS count as empty). Tables are read as streams, so the large holdings tables
do not need to fit in memory.

Writes OUT_DIR/fill-rates.csv: data_set, table, rows, column, filled, filled_share, placeholder_rows.
"""
import csv, io, os, sys, zipfile

PLACEHOLDERS = {"N/A", "NA", "NONE", "0", "000000000", "00000000000000000000"}
csv.field_size_limit(1 << 30)


def tables(zf):
    for info in zf.infolist():
        n = info.filename
        if n.lower().endswith((".tsv", ".txt")) and not n.lower().startswith("__macosx") \
                and "readme" not in n.lower():
            yield n, info


def main():
    outDir, zips = sys.argv[1], sys.argv[2:]
    os.makedirs(outDir, exist_ok=True)
    out = open(os.path.join(outDir, "fill-rates.csv"), "w", newline="")
    w = csv.writer(out)
    w.writerow(["data_set", "table", "rows", "column", "filled", "filled_share", "placeholder_rows"])
    for z in zips:
        ds = os.path.basename(z)[:-4]
        with zipfile.ZipFile(z) as zf:
            for name, info in tables(zf):
                with zf.open(info) as raw:
                    text = io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline="")
                    r = csv.reader(text, delimiter="\t", quoting=csv.QUOTE_NONE)
                    try:
                        header = next(r)
                    except StopIteration:
                        continue
                    filled = [0] * len(header); ph = [0] * len(header); rows = 0
                    for row in r:
                        rows += 1
                        for i, v in enumerate(row[:len(header)]):
                            v = v.strip()
                            if v:
                                if v.upper() in PLACEHOLDERS:
                                    ph[i] += 1
                                else:
                                    filled[i] += 1
                for i, col in enumerate(header):
                    w.writerow([ds, os.path.basename(name), rows, col, filled[i],
                                f"{filled[i] / rows:.4f}" if rows else "", ph[i]])
                out.flush()
                print(f"{ds} {os.path.basename(name)}: {rows} rows, {len(header)} columns", flush=True)
    out.close()


if __name__ == "__main__":
    main()
