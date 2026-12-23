# 2026-12 census: EDGAR XML forms

Many EDGAR forms are submitted as XML against form-specific schemas published in EDGAR's
[technical specifications](https://www.sec.gov/submit-filings/technical-specifications), not as XBRL.
This census measures how much of EDGAR they are, what their schemas contain, and how they could be
modelled with XBRL taxonomies and related to FIBO. It complements the
[2026-12 SEC census](../2026-12-sec/) of XBRL filings and the note
[FIBO and XBRL](../../vocab/fibo-and-xbrl.md).

Stage 1 counts filings by form type from EDGAR's quarterly indexes. Stage 2 inventories the 33 current
XML technical specifications. No filings were read; stage 3, below, would read them.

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
- Data points count what a schema allows, not what filers report. Stage 3 measures what is filled in.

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

## Next: stage 3

Measure what filers actually report, for the high-volume forms (3/4/5, D, N-PORT, 13F, 144, 13D/G): how
often each field is filled, and how often holdings carry an LEI, ISIN, CUSIP or FIGI. The SEC publishes
structured data sets extracted from several of these forms, which would serve for this in place of
reading each filing.
