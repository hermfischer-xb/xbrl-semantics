# IFRS-basis filings vs IFRS 2025 networks (final A/B/C scoring)

IFRS-basis filings: 3,042 (basis from the final FASB run: ifrs when ifrs-full holds more numeric facts than us-gaap). Rescanned with smScanIfrs.py; 0 errors, 0 changed basis. Changes from final: S_std = ifrs-full items scored against ifrs-networks-2025.json (57 networks); text blocks are names ending "Explanatory", with topics from the networks they were injected into; variant B drops the dis-ifrs800500 catalog; soi title keywords add "profit or loss" / "profit and loss" ("comprehensive" still wins → soc); the C title route counts for ifrs-basis filings. Suffixes, ties and everything else are as in final. "other ifrs" = every IFRS-basis filing outside 20-F/40-F/6-K (20-F/A, 6-K/A, 40-F/A, F-1, F-4, POS AM, 424B3 …). The us-gaap rows are copied from the final FASB run for comparison and were not rerun.

## Section alignment (C)

| row | filings | statements aligned | statements type only | parenthetical aligned | Notes aligned | T/D/P aligned | T/D/P own strong | T/D/P inherited | T/D/P not aligned | all disclosures aligned |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20-F ifrs | 1,392 | 99.3% | 0.0% | 99.5% | 43.0% | 58.7% | 29.5% | 29.2% | 41.3% | 55.0% |
| 40-F ifrs | 351 | 99.7% | 0.0% | 99.3% | 47.7% | 62.6% | 32.1% | 30.5% | 37.4% | 59.0% |
| 6-K ifrs | 878 | 99.0% | 0.0% | 99.8% | 47.6% | 57.8% | 28.0% | 29.8% | 42.2% | 55.0% |
| other ifrs | 421 | 99.6% | 0.0% | 99.4% | 42.7% | 56.5% | 28.8% | 27.7% | 43.5% | 52.3% |
| all ifrs | 3,042 | 99.3% | 0.0% | 99.5% | 44.4% | 58.7% | 29.5% | 29.3% | 41.3% | 55.1% |
| 20-F us-gaap (FASB final) | 1,670 | 99.9% | 0.0% | 100.0% | 80.1% | 83.9% | 42.5% | 41.4% | 16.1% | 82.8% |
| 40-F us-gaap (FASB final) | 70 | 100.0% | 0.0% | 100.0% | 83.6% | 83.6% | 43.3% | 40.3% | 16.4% | 83.6% |
| 6-K us-gaap (FASB final) | 1,039 | 99.9% | 0.0% | 99.8% | 82.3% | 84.4% | 42.8% | 41.6% | 15.6% | 83.8% |

## Fact weighting (C)

| row | filings | numeric facts in an aligned section | custom numeric facts in an aligned section | numeric, own-strong only | custom numeric, own-strong only | unaligned disclosure sections | c4 | c4s | c4p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20-F ifrs | 1,392 | 69.2% | 50.0% | 30.3% | 7.4% | 88,953 | 0.0% | 0.0% | 0.0% |
| 40-F ifrs | 351 | 73.0% | 53.2% | 32.6% | 8.6% | 15,919 | 0.0% | 0.0% | 0.0% |
| 6-K ifrs | 878 | 70.7% | 48.6% | 26.0% | 6.2% | 27,264 | 0.1% | 0.1% | 0.1% |
| other ifrs | 421 | 70.4% | 52.6% | 26.1% | 6.8% | 22,129 | 0.0% | 0.0% | 0.0% |
| all ifrs | 3,042 | 69.9% | 50.4% | 29.3% | 7.3% | 154,265 | 0.0% | 0.0% | 0.0% |
| 20-F us-gaap (FASB final) | 1,670 | 88.9% | 79.0% | 45.1% | 23.9% | 24,208 | 0.2% | 0.2% | 1.5% |
| 40-F us-gaap (FASB final) | 70 | 90.4% | 82.7% | 49.2% | 24.1% | 1,127 | 1.2% | 1.2% | 1.8% |
| 6-K us-gaap (FASB final) | 1,039 | 89.6% | 78.1% | 45.3% | 24.1% | 8,275 | 0.2% | 0.3% | 1.6% |

c4 / c4s / c4p as defined compare against the full IFRS network titles, all of which start "Notes - ", so they barely match. With that prefix removed (computed from the unaligned-section records; not counted as aligned):

| row | c4 (prefix removed) | c4s (prefix removed) | c4p (prefix removed) |
|---|---:|---:|---:|
| 20-F ifrs | 1.1% | 1.2% | 1.4% |
| 40-F ifrs | 0.6% | 0.7% | 1.2% |
| 6-K ifrs | 0.6% | 0.7% | 1.0% |
| other ifrs | 1.0% | 1.2% | 1.8% |
| all ifrs | 0.9% | 1.0% | 1.4% |
| 20-F us-gaap (FASB final) | – | – | – |
| 40-F us-gaap (FASB final) | – | – | – |
| 6-K us-gaap (FASB final) | – | – | – |

Why IFRS Notes align less: in the 5% sample, 1,518 of the 2,328 unaligned Notes sections hold exactly one ifrs-full item, a text block. Of the 775 text blocks in them, 770 are catalog-only, i.e. in [800500] but mapped to no topic: these are the IAS 1-referenced text blocks the network file leaves out (DisclosureOfBasisOfPreparationOfFinancialStatements, Borrowings, TradeAndOtherReceivables/Payables, AccountingJudgementsAndEstimates, CommitmentsAndContingentLiabilities, Revenue, CashAndCashEquivalents, FinancialRiskManagement, FinanceIncomeExpense, Provisions …). Mapping them to topics would align most of these Notes, and through inheritance their Tables/Details.


## Taxonomy facts

| row | custom share of numeric facts | ifrs-full local names not in IFRS 2025 | ifrs-full years (filings) |
|---|---:|---:|---:|
| 20-F ifrs | 34.0% | 0.0% | 2022-03-24 15, 2023-03-23 443, 2024-03-27 524, 2025-03-27 410 |
| 40-F ifrs | 33.0% | 0.0% | 2022-03-24 6, 2023-03-23 113, 2024-03-27 125, 2025-03-27 107 |
| 6-K ifrs | 33.4% | 0.0% | 2022-03-24 6, 2023-03-23 215, 2024-03-27 308, 2025-03-27 349 |
| other ifrs | 32.1% | 0.0% | 2022-03-24 3, 2023-03-23 126, 2024-03-27 199, 2025-03-27 93 |
| all ifrs | 33.6% | 0.0% | 2022-03-24 30, 2023-03-23 897, 2024-03-27 1,156, 2025-03-27 959 |
| 20-F us-gaap (FASB final) | 16.5% | – | – |
| 40-F us-gaap (FASB final) | 16.0% | – | – |
| 6-K us-gaap (FASB final) | 14.1% | – | – |

A and B, all ifrs: statements strong A 19.0% / B 18.9%; disclosures strong A 32.4% / B 32.1%; Notes strong A 38.0% / B 39.9%; Notes with a text-block topic (B) 41.8%; text-block agreement among strong sections (B) 94.8%; statement title agrees with best unit (strong, A) 77.2%. Full rows are in aggregate-ifrs-a.csv / aggregate-ifrs-b.csv.

## Top 20 best units (variant A, ifrs rows; 280,804 sections)

| # | unit | label | sections | share |
|---:|---|---|---:|---:|
| 1 | dis-ifrs800500 | Notes - List of notes | 37,214 | 13.3% |
| 2 | dis-ifrs800100 | Notes - Subclassifications of assets, liabilities and equities | 31,408 | 11.2% |
| 3 | dis-ifrs822390 | Notes - Financial instruments | 16,875 | 6.0% |
| 4 | dis-ifrs834120 | Notes - Share-based payment arrangements | 13,437 | 4.8% |
| 5 | dis-ifrs835110 | Notes - Income taxes | 13,178 | 4.7% |
| 6 | dis-ifrs800200 | Notes - Analysis of income and expense | 11,422 | 4.1% |
| 7 | sfp | statement of financial position | 10,416 | 3.7% |
| 8 | dis-ifrs861200 | Notes - Share capital, reserves and other equity interest | 9,879 | 3.5% |
| 9 | dis-ifrs832610 | Notes - Leases | 9,619 | 3.4% |
| 10 | dis-ifrs822100 | Notes - Property, plant and equipment | 9,307 | 3.3% |
| 11 | soi | profit or loss | 9,185 | 3.3% |
| 12 | dis-ifrs818000 | Notes - Related party | 8,767 | 3.1% |
| 13 | dis-ifrs823180 | Notes - Intangible assets | 6,900 | 2.5% |
| 14 | dis-ifrs834480 | Notes - Employee benefits | 6,582 | 2.3% |
| 15 | dis-ifrs871100 | Notes - Operating segments | 6,466 | 2.3% |
| 16 | dis-ifrs817000 | Notes - Business combinations | 5,987 | 2.1% |
| 17 | scf | cash flows | 5,844 | 2.1% |
| 18 | she | changes in equity | 5,028 | 1.8% |
| 19 | dis-ifrs838000 | Notes - Earnings per share | 5,005 | 1.8% |
| 20 | dis-ifrs825480 | Notes - Separate financial statements | 4,777 | 1.7% |

## Top 30 titles of disclosure sections unaligned under C, ifrs rows (154,265 sections)

| # | title | sections | filings | c4s | c4p |
|---:|---|---:|---:|---|---|
| 1 | cash and cash equivalents | 2,229 | 1,037 |  |  |
| 2 | trade and other payables | 1,330 | 600 |  |  |
| 3 | trade and other receivables | 1,312 | 570 |  |  |
| 4 | commitments and contingencies | 1,209 | 636 |  |  |
| 5 | provisions | 1,013 | 565 |  |  |
| 6 | financial risk management | 1,007 | 455 |  |  |
| 7 | revenue | 945 | 507 |  |  |
| 8 | basis of preparation | 881 | 569 |  |  |
| 9 | capital management | 861 | 510 |  |  |
| 10 | commitments | 832 | 417 |  |  |
| 11 | borrowings | 745 | 381 |  |  |
| 12 | other income | 730 | 312 |  |  |
| 13 | general and administrative expenses | 719 | 316 |  |  |
| 14 | other assets | 707 | 307 |  |  |
| 15 | goodwill | 658 | 346 |  |  |
| 16 | other liabilities | 627 | 274 |  |  |
| 17 | trade receivables | 594 | 221 |  |  |
| 18 | expenses by nature | 560 | 230 |  |  |
| 19 | accounts payable and accrued liabilities | 559 | 253 |  |  |
| 20 | finance costs | 539 | 244 |  |  |
| 21 | derivative financial instruments | 536 | 255 |  |  |
| 22 | basis of presentation | 515 | 309 |  |  |
| 23 | equity | 505 | 158 |  |  |
| 24 | material accounting policies | 443 | 170 |  |  |
| 25 | trade payables | 406 | 182 |  |  |
| 26 | significant accounting policies | 401 | 189 |  |  |
| 27 | share capital | 399 | 188 |  |  |
| 28 | operating expenses | 398 | 177 |  |  |
| 29 | summary of significant accounting policies | 393 | 158 |  |  |
| 30 | intangible assets | 390 | 174 |  |  |

Files (ifrs/): per-filing-ifrs.csv, sections-sample-ifrs.csv (5% sample), aggregate-ifrs.csv (C + taxonomy columns), aggregate-ifrs-a.csv / -b.csv, best-units-ifrs.csv, c-unaligned-titles-ifrs.csv, aggregate-ifrs.md, feed-ifrs.tsv, run-ifrs.sh, smAggregateIfrs.py; ../smScanIfrs.py.
