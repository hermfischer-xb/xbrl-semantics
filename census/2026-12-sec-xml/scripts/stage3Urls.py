#!/usr/bin/env python3
"""Write the stage 3 URL list: the SEC's structured data sets for the XML forms that have them, and a
seeded random sample of complete submissions for high-volume XML forms that have none.

  stage3Urls.py FORM_IDX OUT.txt [--per-form 200] [--seed 20261222]

FORM_IDX is one quarter's form.idx (the census uses 2026 Q3). The data-set files are the latest period
listed on each data-set page of the SEC Data Library (https://www.sec.gov/data-research/sec-markets-data)
on 2026-12-22, with each page's readme. Sampled submissions are the complete submission text file
(edgar/data/<cik>/<accession>.txt), which holds every document of the filing, including its XML.
ABS-EE is not sampled: its asset-level exhibits can be very large.
"""
import argparse, random, re

SEC = "https://www.sec.gov"
DATA_SETS = [  # (form, data-set file, readme), latest period as listed 2026-12-22
    ("3/4/5", "/files/datastandardsinnovation/data/insider-transactions-data-sets/2026q3_form345.zip",
     "/files/insider_transactions_readme.pdf"),
    ("D", "/files/datastandardsinnovation/data/form-d-data-sets/2026q3_d.zip", "/files/Form_D.pdf"),
    ("13F", "/files/datastandardsinnovation/data/form-13f-data-sets/01sep2026-30nov2026_form13f.zip",
     "/files/form_13f_readme.pdf"),
    ("N-PORT", "/files/dera/data/form-n-port-data-sets/2026q3_nport.zip", "/files/nport_readme.pdf"),
    ("N-CEN", "/files/dera/data/form-n-cen-data-sets/2026q3_ncen.zip", "/files/ncen_readme.pdf"),
    ("Regulation A", "/files/datastandardsinnovation/data/regulation-data-sets/2026q3_rega.zip", "/files/RegA.pdf"),
    ("C", "/files/dera/data/crowdfunding-offerings-data-sets/2026q3_cf.zip", "/dera/data/crowdfund.pdf"),
    ("N-MFP", "/files/dera/data/form-n-mfp-data-sets/20261109-20261207_nmfp.zip", "/files/nmfp_readme.pdf"),
]
SAMPLE_FORMS = {  # census group -> form types sampled together
    "144": ["144"],
    "13D/G": ["SCHEDULE 13D", "SCHEDULE 13D/A", "SCHEDULE 13G", "SCHEDULE 13G/A"],
    "N-PX": ["N-PX"],
}
ROW = re.compile(r"^(?P<form>.+?)\s{2,}(?P<company>.+?)\s+(?P<cik>\d+)\s+(?P<date>\d{4}-\d\d-\d\d)\s+(?P<file>\S+)\s*$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("formIdx")
    ap.add_argument("out")
    ap.add_argument("--per-form", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261222)
    a = ap.parse_args()
    files = {g: {} for g in SAMPLE_FORMS}  # accession file -> first row (a filing is indexed once per filer)
    started = False
    for line in open(a.formIdx, encoding="latin-1"):
        if not started:
            started = line.startswith("-----")
            continue
        m = ROW.match(line.rstrip("\n"))
        if not m:
            continue
        for g, forms in SAMPLE_FORMS.items():
            if m["form"].strip() in forms:
                files[g].setdefault(m["file"], m["form"].strip())
    rng = random.Random(a.seed)
    with open(a.out, "w") as f:
        f.write("# Stage 3: SEC structured data sets (latest period, 2026-12-22) and their readmes\n")
        for form, zipPath, readme in DATA_SETS:
            f.write(f"{SEC}{zipPath}\n{SEC}{readme}\n")
        for g, byFile in files.items():
            pick = sorted(rng.sample(sorted(byFile), min(a.per_form, len(byFile))))
            f.write(f"\n# Sample: {g}, {len(pick)} of {len(byFile)} filings in {a.formIdx.split('full-index/')[-1]}\n")
            for p in pick:
                f.write(f"{SEC}/Archives/{p}\n")
    print({g: len(v) for g, v in files.items()})


if __name__ == "__main__":
    main()
