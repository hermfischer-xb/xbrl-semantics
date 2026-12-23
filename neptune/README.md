# Filings as RDF graphs

XBRL filings as RDF named graphs for a graph store such as Amazon Neptune, queried with SPARQL 1.1.
The layout keeps three kinds of graph apart: shared taxonomy graphs, one graph per filing holding only
what the filer reported, and inferred graphs (for example section matches) that a query can use or
leave out.

| Folder | What it holds |
|---|---|
| [`rdf-sample/`](rdf-sample/) | Two public 10-K filings, five queries across them, and their results. |

The vocabulary is in [`../vocab/xbrl-graph.ttl`](../vocab/xbrl-graph.ttl). Facts carry the core
dimensions of the Tavi working draft (concept, entity, period, unit, language) with OIM 1.0 value
conventions, so filings from any regulator load into the same shape.

For how FIBO could sit alongside the US GAAP, SRT and IFRS graphs, see
[`../vocab/fibo-and-xbrl.md`](../vocab/fibo-and-xbrl.md).
