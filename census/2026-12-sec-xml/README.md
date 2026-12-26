# 2026-12 census: EDGAR XML forms

Many EDGAR forms are submitted as XML against form-specific schemas published in EDGAR's
[technical specifications](https://www.sec.gov/submit-filings/technical-specifications), not as XBRL.
This census measures how much of EDGAR they are, what their schemas contain, and how they could be
modelled with XBRL taxonomies and related to FIBO. It complements the
[2026-12 SEC census](../2026-12-sec/) of XBRL filings and the note
[FIBO and XBRL](../../vocab/fibo-and-xbrl.md).

Stage 1 counts filings by form type from EDGAR's quarterly indexes. Stage 2 inventories the 33 current
XML technical specifications. Stage 3 measures what filers actually report, from the SEC's structured
data sets and a sample of 600 filings. Stage 4 lists the documents that travel with 14,488 sampled
filings, and counts the filings that carry neither XML nor XBRL though their form has a published
structure. Stage 5 tests whether three kinds of those documents repeat structured data filed for the
same fund or company.

## Findings in brief

- **XML forms are half of EDGAR.** 51.5% of the 2.6 million filings in 2024–2026 are forms with an XML
  specification, against 17.8% carrying XBRL. Forms 3, 4 and 5 alone (579,222) outnumber all XBRL filings.
- **The schemas share an envelope but little else.** 29 of 33 specifications use the same common types.
  The header is mostly submission mechanics, and the cover facts (issuer, address, ticker) sit in each
  form's body under form-specific names.
- **They would map to XBRL in three parts:** `dei` for the report and entity, a form-specific taxonomy
  for the body, and a cube for each repeating table, keyed by row number or by the identifier the row
  carries. The fee-exhibit taxonomy (`ffd`) is the precedent.
- **They fit FIBO better than XBRL filings do.** XBRL facts are mostly financial-statement line items,
  which FIBO does not model. The XML forms record ownership, holdings, offerings, loans and registered
  intermediaries, which it does.
- **Securities holdings carry real identifiers.** A valid CUSIP, ISIN, LEI or FIGI is on 99.5% of 13F
  rows, 98.1% of N-MFP securities and 79.6% of N-PORT holdings (over 99% of equities and debt). So a
  FIBO-typed graph could join holdings across funds and filings without matching labels.
- **Loans and most derivatives do not.** Only 6.2% of N-PORT loan holdings carry a standard identifier.
  Most failures elsewhere are declared absences (`N/A`), not malformed values.
- **Few XML filings come with a report to tag.** 84.6% carry only the XML. About 90,000 (6.7%) carry
  financial statements or holdings beside it:
  - the N-PORT schedule of investments, which lists the same holdings as the XML;
  - financial statements in Form C, X-17A-5 and Regulation A filings, which their XML does not cover.
- **A fifth of EDGAR is untagged but has a structure to tag against.** 576,199 filings (22.0%) carry
  neither XML nor XBRL, though their form, an older version of it, or a related form has a taxonomy or
  XML specification. 95% of them are HTML and 2.4% PDF (ARS and CERT).
- **The documents repeat the structured data, so it can label them.** Annual reports to shareholders
  contain 95.2% of the numbers in the same company's 10-K XBRL. N-PORT schedules hold a median 86% of
  the fund's XML holdings, row by row. Summary prospectuses repeat 61.5% of their fund's prospectus
  XBRL. Chance matches run 0.1–6.7%.
- **About one annual report in eleven needs its fonts repaired before it can be read as text.** 8 of
  50 sampled annual-report PDFs embed fonts with no Unicode map, so text extraction garbles them and
  loses the digits. Matching their glyph outlines against installed fonts rebuilds the map for 7 of
  the 8, which then hold 99.9–100% of their 10-K's facts. 7 of the 8 came through one filing agent,
  which filed 13 of the 50 but 12.1% of all annual reports; weighted by its share, about 9% need the
  repair, and about 3% (one with Type 3 fonts, one scan) still need OCR.

## Headline

EDGAR filings disseminated 2024-01-01 to 2026-12-21, by distinct accession number:

| | Filings | Share |
|---|---:|---:|
| All filings | 2,616,670 | 100% |
| Forms with an XML technical specification | 1,346,638 | 51.5% |
| Filings carrying XBRL | 465,765 | 17.8% |
| Others (HTML or text documents: prospectus supplements, correspondence, proxy material without XBRL, ...) | about 804,000 | 30.7% |

Forms 3, 4 and 5 alone (579,222) outnumber all filings carrying XBRL.

| XML specification | Forms | Filings | Body data points | Tables | Identifiers in the schema |
|---|---|---:|---:|---:|---|
| Ownership | 3, 4, 5 and amendments | 579,222 | 96 | 7 | CIK, ticker |
| Form D | D, D/A | 174,568 | 121 | 12 | CIK, CRD |
| N-PORT | NPORT-P, NPORT-P/A | 156,517 | 1,722 | 100 | LEI, CUSIP, ISIN, ticker, series/class id |
| 13F | 13F-HR, 13F-NT, 13F-CTR and amendments | 128,956 | 55 | 3 | CUSIP, FIGI, CRD |
| Form 144 | 144, 144/A | 109,760 | 47 | 5 | CIK |
| Schedules 13D and 13G | SCHEDULE 13D, 13G and amendments | 65,860 | 121 | 13 | CIK, CUSIP |
| N-PX | N-PX, N-PX/A | 34,129 | 74 | 8 | LEI, CUSIP, ISIN, FIGI, CRD |
| ABS asset-level data | ABS-EE, ABS-EE/A | 21,032 | 621 | 18 | (loan-level, no security identifiers) |
| 24F-2 | 24F-2NT and amendment | 15,297 | 38 | 6 | series/class id |
| Form C | C, C-U, C-AR, C-TR and amendments | 11,491 | 71 | 3 | CIK, CRD |
| N-CEN | N-CEN, N-CEN/A | 10,394 | 565 | 74 | LEI, CRD, CUSIP, ticker, series/class id |
| N-MFP3 | N-MFP3, N-MFP3/A | 10,163 | 195 | 26 | LEI, CUSIP, ISIN, series/class id |
| X-17A-5 | X-17A-5 and amendment | 9,816 | 30 | 0 | |
| Form MA | MA, MA-I, MA-W and amendments | 6,635 | 2,218 | 133 | CRD, CIK |
| Regulation A | 1-A, 1-K, 1-Z, DOS and amendments | 3,968 | 189 | 31 | CIK, CUSIP, CRD |

All 33 specifications, with every form type and year, are in [`results/stage2/`](results/stage2/).
*Body data points* are the leaf elements and attributes of the form's own data: the submission header,
attached-document lists and footnote references are left out. A *table* is a repeating element or
group (maxOccurs above 1), such as a holding, a transaction or a related person.

## What the schemas have in common

- **A shared submission envelope.** 29 of the 33 specifications use the shared `eis_Common` types and
  state and country code lists. The header is mostly submission mechanics: filer CIK and access code
  (23 of 32 specifications), live or test flag (27), contact and notification addresses. Only a few header
  fields are about the report itself: submission type, SEC file number (15), period of report, and fund
  series and class ids.
- **Cover facts in the body.** Issuer name, address, state of incorporation, ticker and similar cover
  data are in each form's own body, under form-specific names (`issuer/issuerTradingSymbol` in Form 4,
  `primaryIssuer` in Form D, `issuerInfo` in Form 144).
- **Tables and enumerations.** Repeating groups carry most of the data: holdings in N-PORT, 13F and
  N-MFP3, transactions in Forms 3, 4 and 5, related persons in Form D, assets in ABS-EE. Code lists are
  extensive: N-PORT has 256 enumerated leaves, Form MA 364, the SBS entity forms 371.
- **Identifiers.** Holdings-level identifiers (LEI, CUSIP, ISIN, ticker, FIGI) appear in the fund and
  holdings forms. Intermediary forms (MA, the SBS entity forms, CFPORTAL, N-CEN) identify firms and
  people by FINRA CRD number. CIK is used for filers and, in some forms, for issuers and reporting persons.

## Modelling with XBRL taxonomies

The forms would map in three parts:

1. **`dei` for the report and entity.** The few report-level header fields (submission type, file number,
   period, series and class ids) and the cover facts in each body correspond to `dei` concepts such as
   `DocumentType`, `EntityFileNumber`, `DocumentPeriodEndDate`, `EntityCentralIndexKey`,
   `EntityRegistrantName`, `EntityAddress...` and `TradingSymbol`.
2. **A form-specific taxonomy for the body.** Most of the content (offering terms, transactions, holdings,
   fund operations, intermediary disclosures) has no counterpart in `dei` or `us-gaap` and would need its
   own concepts, as `oef`, `rr`, `ecd` and `ffd` are for the forms they cover.
3. **Cubes for the tables.** Each repeating group becomes a cube. Its rows are keyed either by a typed
   dimension (a row number, as `ffd:OfferingAxis` does for fee exhibits) or by the identifier the row
   already carries (CUSIP, ISIN, LEI). Enumerations become enumerated domains or extensible-enumeration
   types.

The fee-exhibit taxonomy (`ffd`) is the existing precedent: line-by-line form data modelled with a typed
dimension. Typed dimensions, keyed by a row number or by an identifier, are part of XBRL Dimensions 1.0
and of the cube model in the Tavi working draft.

## Relation to FIBO

The XBRL census found that most XBRL facts are financial-statement line items, which FIBO does not
model. The XML forms are the other way round: they are mostly records of the things FIBO does model.

| Forms | What they record | FIBO classes |
|---|---|---|
| 3, 4, 5; Schedules 13D and 13G | insiders' and large holders' ownership, transactions and control | `fibo-be-oac-cown:BeneficialOwner`, `BeneficialOwnership`; `fibo-fnd-oac-ctl:ControllingParty`; `fibo-sec-eq-eq:Share`; derivative instruments |
| N-PORT, N-MFP3, 13F, N-PX | fund holdings by security; proxy votes | `fibo-sec-fund-fund:MutualFund`, `FundHolding`; securities by CUSIP, ISIN, LEI and FIGI (no proxy-vote class found) |
| N-CEN, 24F-2 | fund registrants, series, classes, service providers | fund and share-class classes; `fibo-fbc-fct-fse:RegisteredInvestmentAdvisor`; `fibo-bp-iss-muni:TransferAgent` |
| D, C, Regulation A | exempt and small offerings | `fibo-sec-sec-iss:SecuritiesOffering`, `ExemptOffering` |
| 144 | proposed sales of restricted or control securities | securities and their sale (no restricted-security class found) |
| ABS-EE | asset-level data for auto loans and leases, residential and commercial mortgages, debt securities | `fibo-loan-spc-cns:MotorVehicleLoan`, `fibo-fbc-dae-dbt:MotorVehicleLease`, `fibo-loan-reln-mtg:Mortgage`, `fibo-sec-dbt-pbs:AssetBackedSecurity`, `fibo-sec-dbt-mbs:MortgageBackedSecurity` |
| MA, TA, ATS-N, CFPORTAL, SBS entity forms, SBSEF, X-17A-5 | registration of intermediaries and market infrastructure | `fibo-fbc-fct-mkt:AlternativeTradingSystem`, `fibo-bp-iss-muni:TransferAgent`, `fibo-bp-iss-pmbs:BrokerDealer`, `fibo-der-drc-swp:SwapDealer` (no municipal-advisor, funding-portal or security-based swap dealer class found) |

Class names were checked against the FIBO source at commit `c1a1fc1` (2026-12-22). They are candidates
for mapping, not a mapping. Where the forms carry LEI, CUSIP, ISIN or FIGI on each row, a FIBO-typed graph
could join filings to each other and to outside reference data without any label matching. That is the
main difference from XBRL filings, where instruments appear as axis members, often filer-defined, and
carry no identifiers.

## Caveats

- 2026 Q4 runs to 2026-12-21, the last date in the index at fetch time (2026-12-22).
- Counts are of filings in EDGAR's public index; non-public submissions such as NPORT-NP are not in it.
  Form SHO, Form 17-H, SH-ER, N-PX CTR, SDR, SBS Dispute Notice, ANE Exception Notice and N-MFP1 have
  no filings in the index for the period.
- Schedules 13D and 13G moved to XML in December 2024. The 36,352 filings in 2024 under the earlier
  text and HTML form types (SC 13D, SC 13G and amendments) are not counted as XML.
- Form types are assigned to a specification by the submission types its header schema lists. Five
  specifications list none (ownership, Form D, 25-NSE, SH-ER, ABS); their form types are assigned from
  the specification titles (`CURATED` in `xmlCensusSummary.py`). The EDGARLink Online specification is not
  assigned any forms: it is the envelope for most HTML, text and XBRL submissions.
- A small number of Schedule 13D and 13G filings (236) also appear in the XBRL index. They are counted
  in both rows.
- The sum of filings over form types (2,616,778) is 108 more than the distinct accessions, because a few
  accessions are indexed under two form types.
- Stage 2 data points count what a schema allows, not what filers report; stage 3 measures what is filled in.

## Reproduce

The scripts are in [`scripts/`](scripts/). They need a User-Agent with a contact, per SEC's fair-access
policy, to fetch.

```sh
SEC_UA="Your Name you@example.com" python3 scripts/fetchList.py scripts/urls-stage12.txt --cache CACHE
python3 scripts/formIndexCensus.py CACHE/https/www.sec.gov/Archives/edgar/full-index results/stage1/by-form-type.csv
python3 scripts/unpackSpecs.py fetch-manifest.tsv SPECS
python3 scripts/xmlSchemaInventory.py SPECS results/stage2
python3 scripts/xmlCensusSummary.py results/stage1/by-form-type.csv results/stage2 results/stage2
```

| File | Contents |
|---|---|
| `results/stage1/by-form-type.csv` | Every form type: filings per year, XBRL filings, filer rows, distinct CIKs |
| `results/stage2/volume-by-spec.csv` | Each specification: its form types and filings per year |
| `results/stage2/specs-summary.csv` | Each specification: body data points, tables, enumerated and numeric leaves, identifier kinds |
| `results/stage2/elements.csv` | Every leaf of every specification: path, type, base type, enumeration count, occurrence, table, documentation |
| `results/stage2/specs.csv`, `submission-types.csv` | Schema files, roots and the submission types each specification lists |

## Stage 3: what filers actually report

Two sources, both fetched 2026-12-22:

- **The SEC's structured data sets** for the eight XML forms that have one (SEC Data Library), latest
  period: Forms 3/4/5, D, N-PORT, N-CEN, Regulation A and C for 2026 Q3, 13F for September to November
  2026, N-MFP for the November 2026 month. Form 144, Schedules 13D and 13G, N-PX and ABS-EE have no
  data set.
- **A sample of complete submissions** for three of those without one: 200 each of Form 144,
  Schedules 13D and 13G, and N-PX, drawn at random (seed 20261222) from 2026 Q3. ABS-EE was not sampled,
  because its asset-level exhibits can be very large.

### Identifiers on holdings

The share of holding rows with a valid identifier. An identifier is *valid* when its check digit holds
(LEI, CUSIP, ISIN) or its format does (FIGI). *None* is a placeholder saying there is none (`N/A`,
`999999999`, `000000000`).

| Data set | Holdings | Issuer LEI | CUSIP | ISIN | FIGI | Any valid |
|---|---:|---:|---:|---:|---:|---:|
| 13F information table (Sep–Nov 2026) | 4,234,472 | – | 99.4% | – | 10.4% | 99.5% |
| N-MFP portfolio securities (Nov 2026) | 48,009 | 71.4% | 92.3% | 82.5% | – | 98.1% |
| N-PORT holdings (2026 Q3) | 5,627,083 | 61.0% | 62.1% | 75.6% | – | 79.6% |
| N-PORT, equity | 1,878,214 | 81.3% | 64.4% | 98.5% | – | 99.4% |
| N-PORT, debt | 1,664,526 | 75.2% | 93.6% | 99.7% | – | 99.8% |
| N-PORT, loans | 1,044,005 | 4.6% | 5.3% | 5.2% | – | 6.2% |
| N-PORT, asset- and mortgage-backed | 442,417 | 68.8% | 99.2% | 99.8% | – | 99.9% |
| N-PORT, foreign-exchange derivatives | 146,942 | 57.0% | 0.1% | 0.0% | – | 57.0% |

- **Securities are well identified, loans are not.** Equities, debt and asset-backed holdings almost
  always carry a valid ISIN or CUSIP. Loans, 19% of N-PORT holdings, almost never do: 95% carry an
  "other" identifier instead, of the filer's or a data vendor's choosing. Derivatives mostly carry only
  the issuer LEI column and an "other" identifier.
- **Failures are almost all declared absences, not errors.** In N-PORT, 2,195,932 holdings give the
  issuer's LEI as `N/A`; only 57 give something malformed (10-digit numbers that look like CIKs).
  609,000 holdings give the CUSIP `000000000`, which passes the check digit and is counted as none.
- **13F options.** Of the 26,936 13F rows whose CUSIP fails the check digit, 24,578 (91%) are option
  positions (`PUTCALL` filled), reported with option codes that do not follow the check digit.
- **Truncated LEIs in N-MFP.** 1,000 N-MFP LEIs are 12 characters long and look like the first 12
  characters of a real LEI. This census does not check whether they are cut short in the filings or in
  the data set.
- **FIGI is still rare in 13F:** 10.4% of rows.

For FIBO, the issuer LEI identifies a legal entity (`cmns-org:LegalEntity`) and the CUSIP, ISIN or FIGI
an instrument. Both are present for most securities holdings, so a FIBO-typed graph could join these
holdings across funds and filings by identifier alone. For loans and most derivatives it could not.

### Fields filled

For each data set, the share of its columns that are filled in at least half of the rows, and in none:

| Data set | Tables | Columns | Filled in ≥ 50% of rows | Never filled |
|---|---:|---:|---:|---:|
| Forms 3/4/5 | 8 | 143 | 47% | 5% |
| Form D | 6 | 110 | 65% | 3% |
| 13F | 7 | 68 | 71% | 0% |
| N-PORT | 30 | 277 | 72% | 2% |
| N-CEN | 43 | 448 | 65% | 10% |
| Regulation A | 15 | 175 | 78% | 3% |
| Form C | 7 | 87 | 75% | 2% |
| N-MFP | 21 | 259 | 60% | 24% |

The data sets are narrower than the schemas: N-PORT's has 277 columns where its schema has 1,722 body
data points. The N-PORT page states that its data set holds only publicly available information; the
Form D and Forms 3/4/5 pages say theirs do not reflect all available information.

From the sampled submissions (body data points of the schema seen in at least one filing, and in at
least half):

| Form | Filings | Body data points | Seen | In ≥ 50% of filings | In ≥ 90% |
|---|---:|---:|---:|---:|---:|
| 144 | 200 | 47 | 47 | 41 | 32 |
| Schedules 13D and 13G | 200 | 117 | 115 | 44 | 3 |
| N-PX | 200 | 74 | 66 | 25 | 16 |

Every element path in the 600 sampled filings is one the stage 2 inventory found in the schema. Schedules
13D and 13G share a specification but use different items, so few of its data points are in most of the
sample. The identifiers they rely on are filled: in Schedules 13D and 13G every sampled filing gives
the issuer's CUSIP, name and class of securities.

| File | Contents |
|---|---|
| `results/stage3/identifier-coverage.csv` | Valid, none and invalid counts per identifier, overall and by N-PORT asset category; 13F with and without options |
| `results/stage3/fill-rates.csv` | Every table and column of the eight data sets: rows, filled, filled share, placeholder rows |
| `results/stage3/sample-paths.csv` | Every element path in the sampled submissions: filings with it, share, whether the inventory has it |
| `results/stage3/sample-summary.csv` | Per sampled form: filings, XML documents, paths, inventory leaves seen |

To reproduce stage 3:

```sh
python3 scripts/stage3Urls.py CACHE/https/www.sec.gov/Archives/edgar/full-index/2026/QTR3/form.idx scripts/urls-stage3.txt
SEC_UA="Your Name you@example.com" python3 scripts/fetchList.py scripts/urls-stage3.txt --cache CACHE --manifest fetch-manifest-stage3.tsv
python3 scripts/dataSetFillRates.py results/stage3 DATA_SET_ZIPS...
python3 scripts/identifierCoverage.py results/stage3/identifier-coverage.csv --nport 2026q3_nport.zip \
    --f13 01sep2026-30nov2026_form13f.zip --nmfp 20261109-20261207_nmfp.zip
python3 scripts/sampleFillRates.py fetch-manifest-stage3.tsv results/stage2/elements.csv results/stage3
```

## Stage 4: documents that travel with the filings

Stage 4 asks two questions:
- Do XML filings come with HTML or PDF reports that could be tagged and tied to the XML data?
- How many filings carry no XML and no XBRL at all, though their form has a published structure?

The answers come from EDGAR filing-index pages, which list every document of a filing with its type
and size. The sample is 100 random filings per form type from 2024–2026, one seed per form type, from
two groups:
- **XML forms:** 63 submission types of the XML specifications.
- **Untagged:** 84 form types filed without XML or XBRL whose form has a related structure.

Form types with fewer than 50 filings were left out. 14,488 of the 14,492 pages fetched parse. Shares
below are weighted by each form type's filings.

### XML filings and their readable documents

84.6% of XML-form filings carry no document a person reads, only the XML, which SEC renders. The ones
that do fall into a few kinds:

| Readable document beside the XML | Filings | Share | Forms | Format |
|---|---:|---:|---|---|
| Schedule of portfolio investments (NPORT-EX) | 70,774 | 5.3% | NPORT-P: 45% of filings | HTML, median 2 MB |
| Offering statement or annual report with financial statements | 8,750 | 0.6% | C, C/A, C-AR, C-TR | PDF in 94–99% |
| Audited financial statements | 7,444 | 0.6% | X-17A-5: 75%; the other 25% are paper | PDF |
| Offering circular or annual report (Parts II and III) | 3,514 | 0.3% | 1-A, 1-A/A, 1-A POS, DOS/A, 1-K: all | HTML, median 0.3–1.4 MB |
| Other exhibits | 60,679 | 4.5% | ABS-EE cover, 13D/G exhibits, N-CEN control report | HTML or text, small |
| Power of attorney only | 55,632 | 4.1% | Forms 3 and 4 | HTML or text |
| None | 1,139,453 | 84.6% | 4, D, 144, 13F, N-MFP, N-PX, 24F-2, MA, TA | |

- **The N-PORT schedule is the strongest case for relating a report to XML.** The HTML schedule
  attached to about half of N-PORT filings lists the same holdings the XML reports. About half
  matches the rule that the schedule is attached for the first and third fiscal quarters only.
- **Financial statements are outside the XML.** In Regulation A, Form C and X-17A-5 the statements
  are in the HTML or PDF. Their XML covers the offering or the filer, not the statements, and nothing
  tags them today. `us-gaap` would cover them.
- **ABS-EE's readable report is filed separately.** The asset-level XML goes with a 10-D, whose
  EX-99.1 distribution report is in 95% of sampled 10-D filings.

### Filings with no XML and no XBRL

804,598 filings in 2024–2026 (30.7%) have neither. `scripts/form-structure.csv` groups each form type
by the structure that exists for it. The grouping is made by hand.

| Structure for the form | Form types | Filings | Share of all filings |
|---|---:|---:|---:|
| Other filings of the form carry XBRL | 60 | 396,070 | 15.1% |
| Older version of a form now filed as XML (SC 13D and 13G) | 4 | 36,383 | 1.4% |
| Content covered by a taxonomy or XML specification used by a related form | 20 | 143,746 | 5.5% |
| No published structure (letters, SEC notices, soliciting material) | 45 | 215,263 | 8.2% |
| Not classified | 208 | 13,136 | 0.5% |

The first three groups are 576,199 filings. In the sample:
- 95.1% have an HTML primary document, 2.5% plain text and 2.4% PDF.
- The plain-text ones are legacy SC 13G and 13G/A, 37% and 44% of those forms.
- The PDF ones are ARS and CERT, PDF in 99% and 100% of filings.

| Group | Largest form types | What the sample shows |
|---|---|---|
| Other filings carry XBRL | 424B2 187k, 6-K 80k, 497 25k, 424B3 22k | Fee-paying forms: 45% of untagged filings before July 2025 carry an HTML fee exhibit, 7% from July 2025 |
| | 10-K 2.6k | 95% carry servicer compliance exhibits (EX-33, 34, 35): asset-backed issuers |
| Now filed as XML | SC 13G/A 23k, SC 13G 8k | Plain text in 37–44% |
| Related form's structure | 497K 63k (`rr`), 10-D 29k (ABS-EE), ARS 9.4k (`us-gaap`), 497VPU 8.6k (`vip`) | 497K HTML, median 94 KB; ARS PDF, median 4.2 MB |

The fee-exhibit drop matches the phase-in of Inline XBRL for fee exhibits. Many untagged filings in the
first group owe nothing in XBRL: a 424B2 pricing supplement with no fee table, for instance.

This stage counts documents and formats. It does not test whether a document's values can be matched
to XML or XBRL data; stage 5 does that for three kinds of document.

| File | Contents |
|---|---|
| `scripts/form-structure.csv` | Hand-made grouping of form types: tier, taxonomy or specification, note |
| `results/stage4/untagged-by-form.csv` | Every form type with untagged filings: tier, structure, untagged, filings, XBRL share |
| `results/stage4/untagged-by-tier.csv` | The groups above, with shares of untagged and of all filings |
| `results/stage4/sample.csv` | The sampled filings: group, form, population, accession, CIK, date, index-page URL |
| `results/stage4/documents.csv` | Every document of the sampled filings: type, format, size, file name, description |
| `results/stage4/filings.csv` | One row per sampled filing: primary format and counts of documents by format |
| `results/stage4/documents-summary.csv` | Per group and form type: shares with HTML, PDF and text, primary formats, median size, top types |

To reproduce stage 4:

```sh
python3 scripts/untaggedCensus.py results/stage1/by-form-type.csv results/stage2/volume-by-spec.csv \
    scripts/form-structure.csv results/stage4
python3 scripts/stage4Urls.py CACHE/https/www.sec.gov/Archives/edgar/full-index results/stage2/volume-by-spec.csv \
    scripts/form-structure.csv scripts/urls-stage4.txt results/stage4/sample.csv
SEC_UA="Your Name you@example.com" python3 scripts/fetchList.py scripts/urls-stage4.txt --cache CACHE --manifest fetch-manifest-stage4.tsv
python3 scripts/filingDocuments.py results/stage4/sample.csv CACHE results/stage4
```

## Stage 5: do the documents repeat the data?

Stage 5 takes three kinds of document from the stage 4 sample and looks for their numbers in
structured data filed for the same fund or company:

| Test | Document | Data it should repeat | Filings |
|---|---|---|---:|
| N-PORT | NPORT-EX schedule of investments (HTML) | The holdings in the same filing's N-PORT XML | 45 |
| Annual report | ARS (PDF) | The facts of the same company's 10-K Inline XBRL, filed a median 42 days earlier | 50 |
| Summary prospectus | 497K (HTML) | The `rr` or `oef` facts of the fund's 485BPOS that name the 497K's share classes | 50 |

The N-PORT test uses every sampled N-PORT-P filing with a schedule. The other two draw 50 of the 100
stage 4 filings at random. A trust often files a separate 485BPOS for each fund, so each 497K is paired
with the latest 485BPOS in the 400 days before it whose XBRL names one of its classes or series. That
is the latest one for 29 of the 50.

Numbers are compared as text, the way each document displays them: "1,234", "0.450" and "0.45%" become
1234, 0.45 and 0.45. Only numbers with at least three significant digits are tested; shorter ones
match by chance too often. A holding counts as found when one table row of the schedule holds its
value (in dollars or thousands) and also its balance or the first word of its name. A 10-K or 485BPOS
fact counts as found when the number the 10-K or 485BPOS displays appears in the document. To measure
chance matches, each document is also tested against the next sampled filing's data (the control).

| Test | Filings scored | Values tested | Found | Found by chance | Median filing |
|---|---:|---:|---:|---:|---:|
| N-PORT schedules laid out as tables | 38 | 12,864 | 59.6% | 0.1% | 86.4% |
| Annual reports | 41 | 34,121 | 95.2% | 6.7% | 100% |
| Summary prospectuses | 36 | 1,459 | 61.5% | 2.5% | 80.0% |

- **Most annual reports contain the 10-K.** 35 of the 41 readable reports include the 10-K itself, and
  99.9% of its facts are found. In the other 6, 76.3% are found, a median of 99.9%: the report repeats
  the financial statements.
- **About one annual report in eleven cannot be read as text until its fonts are repaired.** 8 of
  the 50 PDFs embed fonts that have no ToUnicode map, no `cmap` table and no glyph names. Text
  extraction returns a letter substitution and turns the digits into control characters. 7 of the 8
  came through one filing agent: 7 of its 13 sampled reports, against 1 of the other 37. That agent
  filed 1,136 of the 9,401 annual reports in 2024–2026 (12.1%) but a quarter of the sample, so the
  raw 8 in 50 overstates the rate; weighted by its share, about 9% of annual reports (8.9%) have such
  fonts. With so few filings in each group, the estimate is rough. The fonts can be repaired: see
  below. One more PDF is a scan with no text layer.
- **N-PORT schedules repeat the XML row by row.** The median schedule holds 86.4% of the fund's
  holdings, and 14 of 38 hold 90% or more. Three large funds pull the pooled share down to 59.6%: 650 to
  3,000 holdings each, 15–33% found.
- **Seven N-PORT schedules have no table rows.** They are laid out as positioned text, so values cannot
  be paired with names or balances. Values in dollars alone find 9.4% of their holdings (1.2% by
  chance).
- **Summary prospectuses repeat the fee table and returns but not the bar chart as text.** By kind of
  fact: fee table 82.8%, expense example 74.8%, average annual returns 81.3%, year-by-year returns
  22.4%. Nearly all of these filings also carry a chart image, which a text test cannot read. Many fee
  percentages, like 0.45, have fewer than three significant digits and are not tested.
- **A quarter of the 497Ks are supplements.** 12 of the 50 are headed as supplements (cap ranges,
  adviser changes, fund lists) and repeat no prospectus data. One other 497K has under 2,000
  characters of text and is not scored.

### Repairing fonts with no Unicode map

The fonts in those PDFs are common ones (Calibri, Times New Roman, Montserrat and others), embedded
with glyph numbers only. A subset keeps each glyph's outline as it is in the original font, so
`glyphRemap.py` hashes every drawn glyph and looks it up among the glyphs of the fonts installed on
the machine, whose own `cmap` gives the character. The rebuilt maps go into a copy of the PDF as
ToUnicode streams. No OCR is involved and no font is copied: installed fonts are read only to compute
the match. `valueOverlap.py --fonts DIR ...` repairs each PDF that does not decode before scoring it.

| Annual report | Glyphs matched | 10-K facts found before | After |
|---|---:|---:|---:|
| 6 from the one filing agent, TrueType fonts | 90.2–100% of each | 0.8–15.9% | 99.9–100% |
| 1 from another filer, TrueType fonts | 308 of 309 | 0.5% | 100% |
| 1 from the agent, Type 3 fonts | none | 4.7% | not repaired |

With the repair, 48 annual reports are scored and 96.0% of their values are found (6.3% by chance);
the 41 above were 95.2%. Matching is exact, so the reference font has to be the same version as the
embedded one: the PDF with Montserrat 8.0 headings matched 701 of 777 glyphs against Montserrat 9.0,
and every 10-K fact was still found. The fonts used were Calibri 6.20 (from Microsoft Office), Times New Roman 5.01,
Arial Unicode and Wingdings (macOS), Montserrat 9.000, Titillium Web 1.002 and Quivira 4.1 (free
fonts). The one report left was printed through a PostScript driver that turned its fonts into Type
3 procedures, which have no outlines to match; it, like the scan, needs OCR, or the paired 10-K's
values as a key to its ten digit glyphs. Weighted by the agent's share, about 3% of annual reports
are in that position. The fix belongs at the source: PDF/UA requires every character to map to
Unicode.

A found number shows the value appears in the document, not where. Finding its place, the step a
tagger takes, would follow the same pairing: in N-PORT the matching table row already gives it.

| File | Contents |
|---|---|
| `results/stage5/sample.csv` | The filings tested: document files, the paired filing, days apart, 485BPOS candidates |
| `results/stage5/per-filing.csv` | One row per filing: text status, values tested and found, the control, the pair used |
| `results/stage5/summary.csv` | Per test: the shares above, split by method, 10-K inside the report and supplement |
| `results/stage5/497k-by-kind.csv` | 497K values tested and found by kind of fact |
| `results/stage5/fonts/` | The same three files with `--fonts`: repaired PDFs scored, with status, glyphs matched and facts found before the repair |
| `scripts/urls-stage5.txt` | The documents and paired XBRL zips fetched |
| `scripts/urls-stage5-candidates.txt` | The other candidate 485BPOS zips |

Three paired zips return 404 at SEC; those 497Ks use their next candidate. `valueOverlap.py` needs
`lxml` and poppler's `pdftotext`; `glyphRemap.py` (and `--fonts`) also needs `fonttools` and `pypdf`.
To reproduce stage 5:

```sh
python3 scripts/stage5Urls.py results/stage4 CACHE/https/www.sec.gov/Archives/edgar/full-index \
    scripts/urls-stage5.txt results/stage5/sample.csv --candidates scripts/urls-stage5-candidates.txt
SEC_UA="Your Name you@example.com" python3 scripts/fetchList.py scripts/urls-stage5.txt --cache CACHE --manifest fetch-manifest-stage5.tsv
SEC_UA="Your Name you@example.com" python3 scripts/fetchList.py scripts/urls-stage5-candidates.txt --cache CACHE --manifest fetch-manifest-stage5-candidates.tsv
python3 scripts/valueOverlap.py results/stage5/sample.csv results/stage4 CACHE results/stage5
python3 scripts/valueOverlap.py results/stage5/sample.csv results/stage4 CACHE results/stage5/fonts \
    --fonts ~/Library/Fonts /System/Library/Fonts/Supplemental FOLDER_WITH_CALIBRI
```
