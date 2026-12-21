# SRT pass: srt-aware matching and the 46 SRT networks

Final C, with matching on prefix:local for us-gaap and srt (both by local name across years): S_std = the section's us-gaap + srt items, network names = their us-gaap: + srt: concepts (Abstract/Axis/Member/Domain/Table/LineItems dropped). Text blocks are us-gaap and srt *TextBlock. S0 = FASB networks only; S1 = FASB + the 46 SRT networks (stm-srt-com maps to no unit). Otherwise as final: broad suffixes, deterministic ties, the us-gaap-only title route. Before launch, smScanSrt.py with the us-gaap-only key reproduced final exactly on a 60-filing check, and smScanIfrsSrt.py with IFRS networks only reproduced v2 on 31 IFRS filings.

## us-gaap rows: final → S0 → S1

| row | filings | statements | Notes | T/D/P | disclosures | numeric facts | custom numeric | dis-srt aligned sections (S1) |
|---|---:|---|---|---|---|---|---|---:|
| 10-K | 16,335 | 97.6% → 97.6% → 97.6% | 87.7% → 89.0% → 89.0% | 89.2% → 89.5% → 89.4% | 88.9% → 89.4% → 89.3% | 86.9% → 87.9% → 87.8% | 82.1% → 83.0% → 83.0% | 0 |
| 10-K/A | 2,077 | 97.3% → 97.3% → 97.3% | 81.6% → 82.2% → 82.2% | 83.8% → 84.0% → 84.0% | 83.2% → 83.5% → 83.5% | 85.0% → 85.3% → 85.3% | 79.6% → 80.3% → 80.3% | 0 |
| 10-Q | 46,432 | 97.5% → 97.5% → 97.5% | 89.8% → 89.9% → 89.9% | 89.3% → 89.4% → 89.4% | 89.4% → 89.5% → 89.5% | 85.6% → 85.6% → 85.6% | 82.0% → 82.1% → 82.1% | 0 |
| 10-Q/A | 933 | 98.4% → 98.4% → 98.4% | 81.2% → 81.4% → 81.4% | 83.9% → 84.0% → 84.0% | 83.0% → 83.2% → 83.2% | 88.5% → 88.6% → 88.6% | 80.9% → 81.0% → 81.0% | 0 |
| 20-F us-gaap | 1,670 | 99.9% → 99.9% → 99.9% | 80.1% → 80.3% → 80.3% | 83.9% → 84.0% → 84.0% | 82.8% → 83.0% → 83.0% | 88.9% → 89.0% → 89.0% | 79.0% → 79.1% → 79.1% | 0 |
| 40-F us-gaap | 70 | 100.0% → 100.0% → 100.0% | 83.6% → 83.6% → 83.6% | 83.6% → 83.6% → 83.6% | 83.6% → 83.6% → 83.6% | 90.4% → 90.4% → 90.4% | 82.7% → 82.7% → 82.7% | 0 |
| 6-K us-gaap | 1,039 | 99.9% → 99.9% → 99.9% | 82.3% → 82.4% → 82.4% | 84.4% → 84.4% → 84.4% | 83.8% → 83.8% → 83.8% | 89.6% → 89.6% → 89.6% | 78.1% → 78.2% → 78.2% | 0 |
| 8-K | 181,961 | 100.0% → 100.0% → 100.0% | 90.2% → 91.1% → 91.1% | 91.2% → 91.3% → 91.3% | 91.0% → 91.3% → 91.3% | 91.8% → 91.9% → 91.9% | 82.0% → 82.1% → 82.1% | 0 |
| S-1/F-1 | 2,987 | 99.6% → 99.6% → 99.6% | 76.8% → 77.1% → 77.1% | 82.7% → 82.9% → 82.8% | 80.9% → 81.1% → 81.0% | 86.4% → 86.4% → 86.4% | 81.3% → 81.4% → 81.3% | 0 |
| other | 23,045 | 79.7% → 79.7% → 79.7% | 61.0% → 61.2% → 61.2% | 71.9% → 72.0% → 72.0% | 68.4% → 68.5% → 68.5% | 48.9% → 48.9% → 48.9% | 70.6% → 70.6% → 70.6% | 0 |
| all us-gaap scored | 276,549 | 97.2% → 97.2% → 97.2% | 87.1% → 87.5% → 87.5% | 88.3% → 88.4% → 88.4% | 88.0% → 88.2% → 88.2% | 84.7% → 85.0% → 85.0% | 81.4% → 81.8% → 81.8% | 0 |

Top dis-srt units among C-aligned sections in S1 (all rows; 0 sections): 

Why S1 adds nothing for us-gaap filers: every SRT network has a FASB twin that already lists the same srt concepts (dis-sec-cndfir, dis-sec-vq, dis-sec-re, dis-sec-mort, dis-ei, dis-equity …). Once srt items are in the key, a section matching the SRT network ties with its twin. In the S1 5% sample, 857 of the 858 sections whose best unit is dis-srt-* have margin 1.0, so they are never strong. Their C unit comes from the twin (the text-block topic sorts first, or by parent). Strong grades that the twin earned in S0 are lost to the tie:

| us-gaap basis, all rows | final | S0 | S1 | S1 − S0 |
|---|---:|---:|---:|---:|
| statement sections strong (B) | 167,095 | 167,157 | 167,150 | -7 |
| disclosure sections strong (B) | 2,344,334 | 2,356,388 | 2,348,013 | -8,375 |
| schedule sections strong (B) | 273 | 348 | 291 | -57 |
| T/D/P own strong (C) | 1,419,333 | 1,426,725 | 1,422,996 | -3,729 |
| disclosure sections aligned (C) | 3,656,424 | 3,665,781 | 3,664,948 | -833 |
| numeric facts, own-strong | 36,466,085 | 36,658,038 | 36,611,266 | -46,772 |
| custom numeric facts, own-strong | 2,388,663 | 2,403,646 | 2,401,032 | -2,614 |

The S0 gain comes from srt items and srt text blocks in the FASB networks themselves. Schedule II Notes align via srt:…ValuationAndQualifyingAccountsDisclosureTextBlock in dis-sec-vq, and real-estate Schedule III via dis-sec-re. Schedule I (condensed parent) stays mostly unaligned in both variants: its sections are parent-only statements whose items match the statement networks, not dis-sec-cndfir.

## Watched unaligned titles, 10-K + 10-Q (sections)

| title | final | S0 | S1 |
|---|---:|---:|---:|
| schedule ii - valuation and qualifying accounts | 906 | 0 | 3 |
| …valuation and qualifying accounts… (any title containing) | 2,233 | 50 | 65 |
| …condensed financial information… / …parent company… (any) | 1,051 | 918 | 918 |
| …real estate and accumulated depreciation… (any) | 1,089 | 137 | 152 |

## Top 30 unaligned disclosure titles under S1, 10-K + 10-Q (379,347 sections; final 387,123, S0 378,639)

| # | title | sections S1 | filings | final |
|---:|---|---:|---:|---:|
| 1 | leases | 6,233 | 3,295 | 6,233 |
| 2 | warrants | 4,648 | 2,083 | 4,648 |
| 3 | initial public offering | 3,843 | 2,227 | 3,843 |
| 4 | private placement | 3,470 | 1,999 | 3,470 |
| 5 | nature of operations | 2,063 | 1,521 | 2,063 |
| 6 | prepaid expenses and other current assets | 1,873 | 1,059 | 1,873 |
| 7 | basis of presentation | 1,619 | 1,198 | 1,619 |
| 8 | description of business | 1,481 | 1,096 | 1,481 |
| 9 | schedule of property and equipment | 1,250 | 1,247 | 1,250 |
| 10 | organization | 1,241 | 839 | 1,241 |
| 11 | nature of business | 1,125 | 837 | 1,125 |
| 12 | cybersecurity risk management, strategy, and governance | 986 | 981 | 986 |
| 13 | description of organization and business operations | 812 | 453 | 812 |
| 14 | insider trading arrangements | 801 | 800 | 801 |
| 15 | cybersecurity risk management, strategy and governance | 748 | 748 | 748 |
| 16 | warrant liabilities | 705 | 380 | 705 |
| 17 | commitments and contingencies (narrative) | 696 | 696 | 696 |
| 18 | significant accounting policies | 696 | 679 | 696 |
| 19 | accrued expenses and other current liabilities | 690 | 316 | 690 |
| 20 | schedule of intangible assets | 687 | 686 | 687 |
| 21 | organization and description of business | 652 | 489 | 652 |
| 22 | leases - additional information | 647 | 647 | 647 |
| 23 | summary of significant accounting policies (narrative) | 586 | 586 | 586 |
| 24 | subsequent events (additional information) | 571 | 571 | 571 |
| 25 | common stock | 561 | 335 | 566 |
| 26 | organization and nature of operations | 555 | 365 | 555 |
| 27 | general | 534 | 321 | 534 |
| 28 | schedule of inventory | 500 | 500 | 500 |
| 29 | convertible notes payable | 496 | 224 | 496 |
| 30 | prepaid expenses | 477 | 268 | 477 |

## IFRS rows: v2 → v2 + SRT networks (srt-aware key)

| row | filings | statements | Notes | T/D/P | disclosures | numeric facts | custom numeric | dis-srt aligned sections |
|---|---:|---|---|---|---|---|---|---:|
| 20-F ifrs | 1,392 | 99.3% → 99.3% | 64.7% → 64.8% | 74.3% → 74.4% | 72.0% → 72.1% | 78.6% → 78.7% | 64.7% → 64.9% | 146 |
| 40-F ifrs | 351 | 99.7% → 99.7% | 70.5% → 70.5% | 77.6% → 77.8% | 75.9% → 76.0% | 81.6% → 81.9% | 66.5% → 66.6% | 51 |
| 6-K ifrs | 878 | 99.0% → 99.0% | 68.2% → 68.2% | 72.7% → 72.7% | 71.4% → 71.4% | 77.7% → 77.7% | 59.8% → 59.8% | 12 |
| other ifrs | 421 | 99.6% → 99.6% | 61.3% → 61.3% | 70.9% → 70.9% | 67.9% → 68.0% | 76.7% → 76.8% | 63.0% → 63.2% | 22 |
| all ifrs | 3,042 | 99.3% → 99.3% | 65.4% → 65.5% | 74.0% → 74.1% | 71.8% → 71.9% | 78.5% → 78.6% | 63.9% → 64.0% | 231 |

Top dis-srt units, IFRS: dis-srt-sec-cndfir 138, dis-srt-ei 64, dis-srt-sec-re 8, dis-srt-bt 7, dis-srt-sec-vq 6, dis-srt-sec-supins 3, dis-srt-equity 3, dis-srt-fsbd 2

Files (srt/): aggregate-srt.csv (final / S0 / S1 / v2 / v2+SRT, all columns + srt_aligned_sections), per-filing-S0-srt.csv, per-filing-S1-srt.csv, per-filing-ifrs-srt.csv, c-unaligned-titles-srt.csv (final / S0 / S1 counts), aggregate-srt.md, ifrs-srt-networks.json, run-srt.sh, run-ifrs-srt.sh, aggSrt.py; ../smScanSrt.py, ../smScanIfrsSrt.py.
