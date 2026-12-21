# RDF sample: two 10-K filings as a graph

Two public fiscal-2024 10-K filings, both in the [2026-12 census](../../census/2026-12-sec/)'s 5% section
sample, as N-Quads in named graphs, with five demonstration queries and their results.

| Filing | Company | Filed | Facts (after merging duplicates) |
|---|---|---|---:|
| [0001504776-25-000010](https://www.sec.gov/Archives/edgar/data/1504776/000150477625000010/) | Warby Parker Inc. | 2025-02-27 | 797 |
| [0000950170-25-027728](https://www.sec.gov/Archives/edgar/data/1854139/000095017025027728/) | Zevia PBC | 2025-02-26 | 669 |

Both are consumer-products companies with lease notes, property and equipment reported by type, and
custom concepts placed under standard calculation totals, so every query below returns rows for both.

## Files

| Path | What it is |
|---|---|
| `nquads/taxonomy-<prefix>.nq` | Standard concepts, axes and members the two filings use (us-gaap, srt, dei, ...), with labels and FASB documentation text. Loaded once and shared by all filings. |
| `nquads/taxonomy-fasb-meta-2026.nq` | FASB us-gaap 2026 meta module: traits, class-subclass, dimensional equivalences. |
| `nquads/taxonomy-fasb-sections-2026.nq` | FASB standard sections (83 disclosure topics, 5 statements) with their 490 networks and the concepts each holds. |
| `nquads/filing-<accession>.nq` | One filing: custom concepts and members, sections (cubes), facts, calculation relationships. |
| `nquads/inferred-section-match-2026-12-20.nq` | Census matches of each filer section to a FASB standard section, with route, score and margin. |
| [`../../vocab/xbrl-graph.ttl`](../../vocab/xbrl-graph.ttl) | Every class and property used, with what it means. |
| `queries/*.rq` | The five demonstration queries (SPARQL 1.1). |
| `results/*.csv` | Their results on this sample, from `runQueries.py`. |
| `buildRdfSample.py`, `filings.tsv`, `sections-two-filings.csv` | Builds `nquads/` from the filings' XBRL zips (needs Arelle); the CSV holds the census's section matches for the two filings. |
| `runQueries.py` | Runs the queries locally with rdflib, as Neptune would. |

## Graph layout

Each file is one named graph; the graph IRI is the fourth term of every line.

- **Shared graphs** (`graph/taxonomy/...`) are loaded once. Concept IRIs carry no taxonomy year:
  `https://exbee.dev/id/concept/us-gaap/Revenues` is the same node for a 2024 and a 2026 filing.
- **Per-filing graphs** (`graph/filing/<accession>`) hold what the filer reported. Custom concepts and
  members get filing-local IRIs (`concept/ext/<accession>/<name>`): they have no shared identity.
- **Inferred graphs** (`graph/inferred/...`) hold links nobody reported. Keeping them apart lets a query
  use them or leave them out, and lets a later, better matching run sit beside this one.

A fact node carries the five core dimensions of the Tavi working draft, with OIM 1.0 value conventions:

```
fact  xg:concept  concept/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax
      xg:entity   entity/cik/0001504776
      xg:period   period/2024-01-01T00:00:00--2025-01-01T00:00:00   (oimValue "2024-01-01T00:00:00/2025-01-01T00:00:00")
      xg:unit     unit/iso4217:USD
      xg:value    "771315000"^^xsd:decimal
```

Text facts carry `xg:language` instead of a unit. Taxonomy-defined dimensions appear twice: the axis as a
predicate from fact to member (`?f us-gaap:PropertyPlantAndEquipmentByTypeAxis us-gaap:LeaseholdImprovementsMember`),
and `xg:onAxis` / `xg:dimSignature` for queries that must test "no axis" or "this axis and no other".

A fact with no axis is the total. Queries for totals need `FILTER NOT EXISTS { ?f xg:onAxis ?a }`;
without it, segment and product breakdowns are added into the total.

Periods follow OIM: an end date of 2024-12-31 becomes `2025-01-01T00:00:00`, so "fiscal 2024 year end" is
`xg:end "2025-01-01T00:00:00"^^xsd:dateTime` in the queries.

## The five queries

| Query | Shows | Relies on |
|---|---|---|
| `q1-standard-concept-across-filers` | Annual revenue for both companies, three and two years | Shared concept IRI; total = no axis |
| `q2-search-by-fasb-trait` | Every year-end operating-lease figure, found by FASB trait rather than by concept name (28 rows) | FASB meta graph |
| `q3-dimensional-equivalents` | Leasehold improvements, furniture and fixtures, construction in progress, intangibles: each filer reports them as PP&E on an axis, and the query finds them under the line-item name. Zevia reports equity components both ways, with equal values | FASB dimensional equivalences; axis as predicate |
| `q4-matched-section-across-filers` | The lease maturity schedule of both companies, found through the match to the FASB Leases topic. Both schedules match only by inheritance from their lease note, and each holds filer-specific lines (Warby Parker: tenant improvement allowances, leases not yet commenced) | Inferred graph |
| `q5-custom-concepts-under-standard-totals` | 14 custom concepts and the standard total each adds into, with sign and value | Filer calculations |

Limits seen in the sample:

- The FASB equivalences name exact concepts. Warby Parker's equity statement uses StockholdersEquity on
  the equity-components axis, while FASB's equivalence names StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest,
  so its dimensional equity facts are not found by Q3.
- Q4 depends on the census match. A filer section the census left unmatched is invisible to it.

## Loading into Amazon Neptune

Copy `nquads/` to an S3 bucket in the cluster's region and start a bulk load with `"format": "nquads"`
(Neptune Loader API, `POST /loader`). Neptune's default graph is the union of all named graphs, so the
queries run as written. To run a query without inferred links, name the graphs it may use with
`FROM <graph IRI>` clauses that leave `graph/inferred/...` out.

## Building `nquads/`

`nquads/` is not in git. Its taxonomy graphs carry FASB labels, documentation and section lists, which
are built locally from the taxonomy you download (see [SOURCES.md](../../SOURCES.md)). First build the
standard sections (`common/standard-sections/build.sh`), then:

```
pip install arelle-release rdflib
python3 buildRdfSample.py --out nquads --filings filings.tsv --zips <folder with the two XBRL zips> \
    --sections sections-two-filings.csv \
    --fasb-networks ../../common/standard-sections/generated/fasb-networks-2026.json \
    --fasb-meta <unpacked us-gaap-2026 package>/meta
python3 runQueries.py nquads queries results
```

The zips are at the SEC URLs above (`<accession>-xbrl.zip`). Arelle downloads the 2024 taxonomies on
first use. SEC inline transformations need Arelle's EDGAR/transform plug-in; the builder warns if it is
missing.
