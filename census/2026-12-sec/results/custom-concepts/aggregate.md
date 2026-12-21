# Custom-concept share of facts, cached EDGAR filings

Corpus: 378,658 filings, filed 2023-12-29 … 2026-10-30 (EDGAR monthly XBRL feeds 2024-01 … 2026-10: 379,220 accessions; 186 have no cached zip, 376 list no XBRL instance and were skipped). 2 cached zips are corrupt (BadZipFile: 0001171843-24-005076, 0001104659-24-041603), a cache gap, not refetched.

Form type from the RSS feed. A filing's fee-exhibit documents (ffd facts and no us-gaap facts) are split out into the fee-exhibit row, so a filing can count in two rows. 66,675 filings carry only a fee exhibit. Form groups: N-CSR/N-CSRS includes /A; S-1/F-1 includes S-1/A and F-1/A; 485BPOS/497 is exactly those two; other amendments (8-K/A, 20-F/A …) are under "other".

Custom = namespace is the targetNamespace of an .xsd in the zip. Fallback (no .xsd in the zip): host not fasb.org / xbrl.sec.gov / xbrl.ifrs.org / xbrl.org. Its use is the last column, and it is almost entirely fee-only filings. Facts are counted as reported, with no dedup; numeric counts include nil.

FASB meta columns: share of us-gaap numeric facts whose local name is in the 2026 trait-concept targets / class-subclass (source or target) / concept-dimensional-equivalent sources. Matched by local name across taxonomy years. "not in 2026" = distinct us-gaap local names per filing absent from us-gaap-2026.xsd, pooled.

| row | filings | custom % facts | custom % numeric | median filing custom % numeric | std facts w/ custom member | facts on custom axis | us-gaap num: trait | class-subclass | dim-equiv | us-gaap names not in 2026 | fallback |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all rows | 380,273 | 11.6% | 12.7% | 0.0% | 39.8% | 1.3% | 60.8% | 19.5% | 5.6% | 0.0% | 66,668 |
| 10-K | 16,336 | 13.4% | 13.5% | 12.6% | 28.5% | 1.1% | 57.8% | 20.6% | 3.9% | 0.0% | 0 |
| 10-K/A | 2,077 | 14.2% | 15.2% | 0.0% | 24.8% | 0.5% | 60.2% | 20.1% | 6.8% | 0.0% | 0 |
| 10-Q | 46,436 | 12.1% | 12.2% | 10.7% | 26.6% | 1.0% | 62.7% | 19.1% | 5.9% | 0.0% | 0 |
| 10-Q/A | 933 | 15.1% | 15.3% | 10.6% | 27.6% | 0.6% | 64.5% | 19.0% | 10.0% | 0.0% | 0 |
| 20-F | 3,062 | 28.5% | 28.4% | 20.4% | 38.4% | 6.9% | 62.1% | 21.7% | 4.9% | 0.0% | 0 |
| 40-F | 421 | 30.7% | 30.9% | 27.7% | 41.1% | 7.0% | 60.1% | 24.6% | 2.4% | 0.0% | 0 |
| 6-K | 1,917 | 26.6% | 26.3% | 17.7% | 33.2% | 5.2% | 62.1% | 23.0% | 6.5% | 0.0% | 0 |
| 8-K | 181,961 | 0.6% | 14.0% | 0.0% | 7.2% | 0.1% | 60.7% | 19.7% | 3.7% | 0.0% | 0 |
| N-CSR/N-CSRS | 13,558 | 0.0% | 0.0% | 0.0% | 98.4% | 0.0% | 0.2% | 0.0% | 0.0% | 0.0% | 0 |
| 485BPOS/497 | 18,707 | 0.1% | 0.1% | 0.0% | 97.4% | 0.0% | – | – | – | – | 0 |
| S-1/F-1 | 3,140 | 18.3% | 18.1% | 13.7% | 35.9% | 0.8% | 58.7% | 18.2% | 8.9% | 0.0% | 0 |
| SD | 125 | 3.3% | 7.2% | 0.0% | 41.0% | 0.0% | – | – | – | – | 0 |
| fee exhibits (EX-FILING FEES) | 68,292 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | – | – | – | – | 66,668 |
| other | 23,308 | 12.4% | 13.7% | 0.0% | 40.8% | 0.9% | 58.5% | 18.1% | 11.0% | 0.0% | 0 |
| 10-K filed 2024 | 5,527 | 13.6% | 13.5% | 12.5% | 28.5% | 1.3% | 57.7% | 21.0% | 4.2% | 0.1% | 0 |
| 10-K filed 2025 | 5,547 | 13.3% | 13.4% | 12.5% | 28.8% | 1.1% | 58.3% | 20.7% | 3.9% | 0.0% | 0 |
| 10-K filed 2026 | 5,262 | 13.4% | 13.6% | 12.8% | 28.2% | 1.0% | 57.6% | 20.1% | 3.7% | 0.0% | 0 |
| 10-Q filed 2023 | 1 | 15.4% | 17.2% | 17.2% | 2.2% | 0.0% | 71.6% | 14.4% | 21.3% | 0.0% | 0 |
| 10-Q filed 2024 | 17,207 | 12.1% | 12.1% | 10.4% | 26.2% | 1.1% | 63.0% | 19.3% | 6.3% | 0.0% | 0 |
| 10-Q filed 2025 | 16,754 | 12.2% | 12.3% | 10.9% | 26.8% | 0.9% | 63.0% | 18.8% | 5.9% | 0.0% | 0 |
| 10-Q filed 2026 | 12,474 | 12.0% | 12.1% | 11.1% | 26.6% | 0.9% | 62.1% | 19.2% | 5.5% | 0.0% | 0 |

8-K: most 8-Ks carry only cover-page dei facts (median custom share 0). The 14.0% numeric custom share comes from the minority with earnings or financial-statement exhibits. N-CSR and 485BPOS/497 facts are oef/rr/dei standard concepts placed on fund/class custom members, hence ~98% custom-member.

srt numeric facts in the 2026 srt trait set: 8.1% (pooled, all rows).

RSS form vs dei:DocumentType (main part): 5,779 of 311,981 differ. Top pairs:

| RSS form | dei:DocumentType | filings |
|---|---|---:|
| 497 | N-4 | 1,947 |
| 485BPOS | N-4 | 1,356 |
| 486BPOS | N-2 | 599 |
| 497 | N-6 | 357 |
| 485BPOS | N-6 | 316 |
| 487 | S-6 | 301 |
| N-CSRS | N-CSR | 145 |
| N-CSR/A | N-CSR | 132 |
| SD | 2.01 SD | 125 |
| POS AMI | N-2 | 95 |
| S-6/A | S-6 | 61 |
| POS EX | N-2 | 47 |
| 485BPOS | EX-99.4R HISTORIC|N-4 | 46 |
| 8-K/A | 8-K | 35 |
| S-1/A | S-1 | 23 |

us-gaap namespace year (main part): (none) 216,371, 2022 129, 2023 16,650, 2024 36,292, 2025 32,839, 2026 9,700

Files: per-filing.csv (one row per filing and part), aggregate.csv (all columns, counts included), by-form.csv (every RSS form type), ccScan.py, ccAggregate.py.
