# xbrl-semantics

Research on the semantics of XBRL filings: how facts, cubes, sections and concepts can be modelled
as graphs, how far filings line up across filers and regulators, and experiments with the Tavi
(OIM Taxonomy) working draft.

**Provenance.** Independent research by Exbee Ltd ([exbee.dev](https://exbee.dev)), written by Herm
Fischer, based on public regulatory filings, published taxonomies and the published Public Working
Draft of the XBRL Tavi specification. It is not part of any client engagement, and it is not funded
by, produced for, or produced on the resources of any regulator or client. It is not affiliated with
the XBRL International working groups and draws on no non-public working-group material.

## Directions

| Folder | What it holds |
|---|---|
| [`census/`](census/) | Measurements over filing corpora. Each study sits in a dated folder and is not changed after publication; later runs get a new folder. |
| [`census/2026-12-sec/`](census/2026-12-sec/) | 378,658 SEC XBRL filings (2024-01 to 2026-10): share of custom (filer-defined) concepts, and how many filer sections and facts can be matched to FASB, SRT and IFRS standard sections. |
| [`census/2026-12-sec-xml/`](census/2026-12-sec-xml/) | EDGAR forms filed as XML rather than XBRL: filings by form type 2024–2026 (51.5% of all filings, against 17.8% with XBRL), an inventory of the 33 XML technical specifications, how they would map to XBRL taxonomies and to FIBO, which HTML and PDF documents travel with them, the 22.0% of filings with neither XML nor XBRL whose form has a published structure, and whether those documents repeat the structured data. |
| [`neptune/`](neptune/) | Filings as RDF named graphs for a graph store such as Amazon Neptune. |
| [`neptune/rdf-sample/`](neptune/rdf-sample/) | Two public 10-K filings as N-Quads, five SPARQL queries across them, and their results. |
| [`tavi/`](tavi/) | Experiments with the published Tavi working draft. |
| [`vocab/`](vocab/) | The graph vocabulary (`https://exbee.dev/ns/xbrl-graph#`), shared by all directions. |
| [`common/`](common/) | Code shared by the studies: filing feed indexes per regulator, and builders for each standard setter's standard sections. |

Regulators and standard setters are added as studies need them. Each one needs a feed builder under
`common/feeds/` and, where it publishes a taxonomy, a standard-sections builder under
`common/standard-sections/`; the census and graph code stays the same.

## Taxonomy-derived files are built locally

Standard taxonomies are published under their owners' terms of use, and not all of them allow
derived extracts to be redistributed. This repository therefore holds the code that derives what the
studies need from each taxonomy, not the derived files. Download the taxonomies yourself and run
[`common/standard-sections/build.sh`](common/standard-sections/build.sh); see [SOURCES.md](SOURCES.md).

## Licences

Copyright © 2026 Exbee Ltd.

- Code: Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)).
- Results, write-ups and the vocabulary: CC BY 4.0 ([LICENSE-results.md](LICENSE-results.md)).
- Taxonomies and anything derived from them stay under their owners' terms ([SOURCES.md](SOURCES.md)).
