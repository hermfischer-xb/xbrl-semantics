# FINAL: sections vs FASB us-gaap 2026 networks (A, B, C rerun with the three fixes)

Same corpus (378,658 filings, 2 corrupt zips). Changes from A/B/C (smScanFinal.py; smScan.py and the A/B/C files are unchanged):
1. Title suffixes are parsed broadly: Detail*, Details Textual/Narrative, Narrative and numbered Details → Details; Table → Tables; Policy → Policies; Parentheticals → Parenthetical.
2. Network ties are broken deterministically: larger overlap, then smaller |N|, then role URI ascending.
3. The C statement title route counts only for us-gaap-basis filings. IFRS statements with a title type are "type only": not aligned, and their facts don't count as aligned.
4. c4p, reported only: like c4s, against the FASB title up to its first comma.

## 1. Reclassified suffixes (298,559 sections, all filings)

| category | suffix | sections |
|---|---|---:|
| Disclosure | (detail) | 191,177 |
| Disclosure | (details textual) | 44,811 |
| Disclosure | (details N) | 33,580 |
| Statement | (parentheticals) | 20,132 |
| Disclosure | (parentheticals) | 3,521 |
| Disclosure | (table) | 1,341 |
| Disclosure | (policy) | 1,098 |
| Disclosure | (detail N) | 754 |
| Disclosure | (details textuals) | 483 |
| Disclosure | (detailsN) | 478 |
| Disclosure | (details-N) | 306 |
| Disclosure | (detail narrative) | 281 |
| Disclosure | (detail textuals) | 244 |
| Disclosure | (detailN) | 196 |
| Disclosure | (details - textuals) | 50 |
| Disclosure | (details - textual) | 39 |
| Disclosure | (narrative) | 27 |
| Disclosure | (details - narrative) | 22 |
| Disclosure | (details - N) | 11 |
| Disclosure | (detail textual) | 6 |
| … | 1 more (suffix-reclass-final.csv) | 2 |

## 2. Ties

best_units changed against the C run in 429 filings, and against the first (A/B) run in 312. For reference, the first run and the C run differed from each other in 435 filings. Suffixes don't enter scoring, so these differences are tie-breaks only.

## 3. Section alignment (C final)

| row | filings | statements aligned | statements type only (IFRS) | parenthetical aligned | Notes aligned | T/D/P aligned | T/D/P own strong | T/D/P inherited | T/D/P not aligned | all disclosures aligned |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all scored rows | 279,716 | 93.3% | 3.9% | 94.4% | 80.8% | 81.4% | 43.0% | 38.4% | 18.6% | 81.3% |
| 10-K | 16,336 | 97.6% | 0.0% | 95.6% | 87.7% | 89.2% | 50.0% | 39.2% | 10.8% | 88.9% |
| 10-K/A | 2,077 | 97.3% | 0.0% | 94.7% | 81.6% | 83.8% | 45.5% | 38.2% | 16.2% | 83.2% |
| 10-Q | 46,436 | 97.5% | 0.0% | 95.3% | 89.8% | 89.3% | 46.0% | 43.3% | 10.7% | 89.4% |
| 10-Q/A | 933 | 98.4% | 0.0% | 97.5% | 81.2% | 83.9% | 40.7% | 43.2% | 16.1% | 83.0% |
| 20-F us-gaap | 1,670 | 99.9% | 0.0% | 100.0% | 80.1% | 83.9% | 42.5% | 41.4% | 16.1% | 82.8% |
| 20-F ifrs | 1,392 | 0.0% | 96.1% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% |
| 40-F us-gaap | 70 | 100.0% | 0.0% | 100.0% | 83.6% | 83.6% | 43.3% | 40.3% | 16.4% | 83.6% |
| 40-F ifrs | 351 | 0.0% | 99.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% |
| 6-K us-gaap | 1,039 | 99.9% | 0.0% | 99.8% | 82.3% | 84.4% | 42.8% | 41.6% | 15.6% | 83.8% |
| 6-K ifrs | 878 | 0.0% | 96.5% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% |
| 8-K | 181,961 | 100.0% | 0.0% | 99.0% | 90.2% | 91.2% | 53.3% | 37.9% | 8.8% | 91.0% |
| N-CSR/N-CSRS | 13,558 | – | – | – | – | – | – | – | – | – |
| 485BPOS/497 | 18,707 | – | – | – | – | – | – | – | – | – |
| S-1/F-1 | 3,140 | 93.6% | 5.9% | 97.6% | 69.5% | 74.8% | 38.2% | 36.6% | 25.2% | 73.1% |
| SD | 125 | – | – | – | – | – | – | – | – | – |
| fee exhibits (EX-FILING FEES) | 66,675 | – | – | – | – | – | – | – | – | – |
| other | 23,308 | 69.8% | 12.3% | 93.4% | 49.3% | 57.1% | 29.2% | 27.9% | 42.9% | 54.6% |
| 10-K filed 2024 | 5,527 | 98.0% | 0.0% | 96.4% | 86.3% | 88.2% | 49.8% | 38.4% | 11.8% | 87.8% |
| 10-K filed 2025 | 5,547 | 97.7% | 0.0% | 95.7% | 88.5% | 89.4% | 50.1% | 39.2% | 10.6% | 89.2% |
| 10-K filed 2026 | 5,262 | 97.0% | 0.0% | 94.6% | 88.5% | 90.0% | 50.0% | 40.0% | 10.0% | 89.7% |
| 10-Q filed 2024 | 17,207 | 97.9% | 0.0% | 95.8% | 87.9% | 88.7% | 46.0% | 42.7% | 11.3% | 88.5% |
| 10-Q filed 2025 | 16,754 | 97.4% | 0.0% | 95.2% | 90.8% | 89.4% | 46.0% | 43.5% | 10.6% | 89.8% |
| 10-Q filed 2026 | 12,474 | 97.1% | 0.0% | 94.7% | 91.0% | 89.9% | 46.0% | 43.9% | 10.1% | 90.2% |

## 4. Fact weighting (C final)

| row | filings | numeric facts in an aligned section | custom numeric facts in an aligned section | numeric, own-strong only | custom numeric, own-strong only | unaligned disclosure sections | c4 | c4s | c4p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all scored rows | 279,716 | 77.9% | 66.4% | 39.9% | 18.0% | 843,684 | 2.6% | 2.9% | 4.4% |
| 10-K | 16,336 | 86.9% | 82.1% | 49.8% | 26.0% | 136,058 | 0.8% | 0.9% | 2.9% |
| 10-K/A | 2,077 | 85.0% | 79.6% | 41.0% | 21.0% | 7,739 | 0.5% | 0.6% | 2.0% |
| 10-Q | 46,436 | 85.6% | 81.9% | 42.5% | 20.9% | 251,065 | 0.8% | 0.9% | 2.9% |
| 10-Q/A | 933 | 88.5% | 80.9% | 38.0% | 18.0% | 5,957 | 0.2% | 0.4% | 1.6% |
| 20-F us-gaap | 1,670 | 88.9% | 79.0% | 45.1% | 23.9% | 24,208 | 0.2% | 0.2% | 1.5% |
| 20-F ifrs | 1,392 | 0.0% | 0.0% | 0.0% | 0.0% | 197,630 | 5.0% | 5.5% | 6.7% |
| 40-F us-gaap | 70 | 90.4% | 82.7% | 49.2% | 24.1% | 1,127 | 1.2% | 1.2% | 1.8% |
| 40-F ifrs | 351 | 0.0% | 0.0% | 0.0% | 0.0% | 38,847 | 4.9% | 5.9% | 6.5% |
| 6-K us-gaap | 1,039 | 89.6% | 78.1% | 45.3% | 24.1% | 8,275 | 0.2% | 0.3% | 1.6% |
| 6-K ifrs | 878 | 0.0% | 0.0% | 0.0% | 0.0% | 60,529 | 5.6% | 6.3% | 7.3% |
| 8-K | 181,961 | 91.8% | 82.0% | 52.3% | 24.9% | 839 | 0.5% | 0.6% | 3.2% |
| N-CSR/N-CSRS | 13,558 | – | – | – | – | – | – | – | – |
| 485BPOS/497 | 18,707 | – | – | – | – | – | – | – | – |
| S-1/F-1 | 3,140 | 79.2% | 69.4% | 31.4% | 13.8% | 48,053 | 1.9% | 2.1% | 3.5% |
| SD | 125 | 0.0% | 0.0% | 0.0% | 0.0% | 0 | – | – | – |
| fee exhibits (EX-FILING FEES) | 66,675 | – | – | – | – | – | – | – | – |
| other | 23,308 | 42.5% | 48.7% | 17.8% | 10.5% | 63,357 | 3.7% | 4.1% | 5.3% |
| 10-K filed 2024 | 5,527 | 87.1% | 81.0% | 50.6% | 26.6% | 49,465 | 0.7% | 0.9% | 3.0% |
| 10-K filed 2025 | 5,547 | 87.2% | 82.5% | 49.7% | 25.9% | 45,343 | 0.9% | 1.0% | 2.9% |
| 10-K filed 2026 | 5,262 | 86.5% | 82.9% | 49.1% | 25.7% | 41,250 | 0.7% | 0.8% | 2.8% |
| 10-Q filed 2024 | 17,207 | 86.5% | 80.8% | 44.3% | 21.7% | 99,479 | 0.7% | 0.9% | 3.0% |
| 10-Q filed 2025 | 16,754 | 85.5% | 82.7% | 41.9% | 20.5% | 88,213 | 0.8% | 0.9% | 3.0% |
| 10-Q filed 2026 | 12,474 | 84.4% | 82.4% | 40.9% | 20.5% | 63,372 | 0.7% | 0.9% | 2.7% |

## 5. Final vs C, 10-K and 10-Q (percentage points)

| row | sections Notes / T/D/P (C → final) | statements aligned | Notes aligned | T/D/P aligned | T/D/P inherited | disclosures aligned | numeric in aligned | custom numeric in aligned | custom numeric own strong |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 10-K | 371,144 / 851,419 → 291,059 / 931,504 | 97.5% → 97.6% (+0.1) | 77.7% → 87.7% (+10.0) | 89.2% → 89.2% (+0.0) | 38.4% → 39.2% (+0.8) | 85.7% → 88.9% (+3.2) | 84.4% → 86.9% (+2.5) | 76.8% → 82.1% (+5.3) | 26.0% → 26.0% (+0.0) |
| 10-Q | 788,226 / 1,584,987 → 655,816 / 1,717,397 | 97.4% → 97.5% (+0.1) | 80.6% → 89.8% (+9.2) | 89.2% → 89.3% (+0.1) | 42.4% → 43.3% (+0.9) | 86.4% → 89.4% (+3.0) | 83.2% → 85.6% (+2.4) | 76.5% → 81.9% (+5.4) | 20.9% → 20.9% (+0.0) |

A and B on the final parsing, 10-K + 10-Q pooled: Notes strong A 1.5% / B 84.9%; disclosures strong A 23.9% / B 57.3%; T/D/P parent link exact 39.1%, with prefix 87.9%. Full rows are in aggregate-final-a.csv and aggregate-final-b.csv.

## 6. Top 30 titles of disclosure sections still unaligned under final C, 10-K + 10-Q (387,123 sections)

| # | title | sections | filings | c4s | c4p |
|---:|---|---:|---:|---|---|
| 1 | leases | 6,233 | 3,295 |  | dis-leas |
| 2 | warrants | 4,648 | 2,083 |  |  |
| 3 | initial public offering | 3,843 | 2,227 |  |  |
| 4 | private placement | 3,470 | 1,999 |  |  |
| 5 | nature of operations | 2,063 | 1,521 |  |  |
| 6 | prepaid expenses and other current assets | 1,873 | 1,059 |  |  |
| 7 | basis of presentation | 1,619 | 1,198 |  |  |
| 8 | description of business | 1,481 | 1,096 |  |  |
| 9 | schedule of property and equipment | 1,250 | 1,247 |  |  |
| 10 | organization | 1,241 | 839 |  | dis-ocpfs |
| 11 | nature of business | 1,125 | 837 |  |  |
| 12 | cybersecurity risk management, strategy, and governance | 986 | 981 |  |  |
| 13 | schedule ii - valuation and qualifying accounts | 906 | 809 |  |  |
| 14 | description of organization and business operations | 812 | 453 |  |  |
| 15 | insider trading arrangements | 801 | 800 |  |  |
| 16 | cybersecurity risk management, strategy and governance | 748 | 748 |  |  |
| 17 | warrant liabilities | 705 | 380 |  |  |
| 18 | commitments and contingencies (narrative) | 696 | 696 |  |  |
| 19 | significant accounting policies | 696 | 679 |  |  |
| 20 | accrued expenses and other current liabilities | 690 | 316 |  |  |
| 21 | schedule of intangible assets | 687 | 686 |  |  |
| 22 | organization and description of business | 652 | 489 |  |  |
| 23 | leases - additional information | 647 | 647 |  |  |
| 24 | summary of significant accounting policies (narrative) | 586 | 586 |  |  |
| 25 | subsequent events (additional information) | 571 | 571 |  |  |
| 26 | common stock | 566 | 335 |  |  |
| 27 | organization and nature of operations | 555 | 365 |  |  |
| 28 | general | 534 | 321 |  |  |
| 29 | schedule of inventory | 500 | 500 |  |  |
| 30 | convertible notes payable | 496 | 224 |  |  |

Files (*-final): per-filing-final.csv (all A/B/C columns + suffix_reclass), sections-sample-final.csv (adds c4p_topic), aggregate-final-a.csv / -b.csv / -c.csv, suffix-reclass-final.csv, c-unaligned-titles-final.csv, aggregate-final.md, smScanFinal.py, smAggregateFinal.py, run-final.sh.
