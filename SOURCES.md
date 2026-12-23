# Sources and their terms

| Source | Publisher | Used for | Terms | In this repository |
|---|---|---|---|---|
| SEC XBRL filings and monthly XBRL RSS feeds | U.S. Securities and Exchange Commission | Census corpus; RDF sample filings | Public records ([SEC fair access](https://www.sec.gov/os/accessing-edgar-data): declare a User-Agent, under 10 requests a second) | Results computed from filings; filer section titles in result tables; the two sample filings' own content in the RDF sample |
| EDGAR quarterly full-index files and EDGAR XML technical specifications | U.S. Securities and Exchange Commission | XML-forms census: filings by form type; schema inventory | Public records (SEC fair access, as above) | Counts by form type; the schema inventory, including the schemas' documentation text |
| Financial Industry Business Ontology (FIBO) | EDM Council | FIBO note; candidate FIBO classes in the XML-forms census | [MIT licence](https://github.com/edmcouncil/fibo/blob/master/LICENSE) | Class names only |
| US GAAP Financial Reporting Taxonomy 2026 | Financial Accounting Foundation (FASB) | FASB standard sections; FASB meta module (traits, class-subclass, dimensional equivalents) | [Authorized Uses](https://xbrl.fasb.org/terms/TaxonomiesTermsConditions.html) | Builders only; derived files are built locally |
| SEC Reporting Taxonomy (SRT) 2026 | Financial Accounting Foundation (FASB) | SRT standard sections; srt concepts in the matching key | [Authorized Uses](https://xbrl.fasb.org/terms/SRT_TermsConditions.html) | Builders only; derived files are built locally |
| IFRS Accounting Taxonomy 2025 | IFRS Foundation | IFRS standard sections | [IFRS Taxonomy terms and conditions](https://www.ifrs.org/content/dam/ifrs/about-us/legal-and-governance/legal-docs/taxonomy/taxonomy-terms-and-conditions.pdf) | Builders only; derived files are built locally |
| XBRL Tavi (OIM Taxonomy) Public Working Draft | XBRL International | Core dimensions and cube semantics followed by the graph layout | [XBRL International IP policy](https://www.xbrl.org/legal/) | Concepts referred to by name; no specification text |

## Why derived files are not distributed

- **FASB (US GAAP, SRT).** The taxonomies may be incorporated without change, in whole or in part,
  in works that comment on, explain or assist in their use, provided FASB's Authorized Uses notice is
  on the first page, and they may not be modified. The standard-section lists the studies use are
  reorganised extracts, so they are built locally instead of being published here.
- **IFRS Foundation.** The licence permits distributing the taxonomy only in full, for personal or
  professional use, and excludes amendments and commercial use (which the terms define to include
  research databases). Extracts may not be distributed. The builders read the taxonomy you have
  downloaded and write the lists for your own use.

Result tables refer to standard concepts and sections by name and code, as any commentary on the
taxonomies does, and carry counts computed from filings.

## Getting the taxonomies

- https://xbrl.fasb.org/us-gaap/2026/us-gaap-2026.zip
- https://xbrl.fasb.org/srt/2026/srt-2026.zip
- IFRS Accounting Taxonomy 2025 (IFRSAT-2025): https://www.ifrs.org/issued-standards/ifrs-taxonomy/

Unpack them and run:

```
common/standard-sections/build.sh <us-gaap-2026 dir> <srt-2026 dir> [<IFRSAT-2025/full_ifrs dir>]
```

On 2026-12-21 this reproduced, byte for byte, the files the 2026-12 census used.

US GAAP and SRT: © Financial Accounting Foundation. All rights reserved. Authorized uses are set
forth at the links above. IFRS Accounting Taxonomy: © IFRS Foundation. All rights reserved.
