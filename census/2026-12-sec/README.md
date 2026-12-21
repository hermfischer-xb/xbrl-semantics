# Census 2026-12: SEC XBRL filings

Two measurements over every XBRL filing in the SEC's public monthly XBRL RSS feeds from January 2024
to October 2026 (https://www.sec.gov/Archives/edgar/monthly/): 378,658 filings, read from a local
copy of each filing's XBRL zip. Two zips were corrupt and are counted as errors. Run 2026-12-20.

1. **Custom concepts.** What share of facts, members and axes are filer-defined rather than taken from
   a standard taxonomy, by form type; and how many us-gaap facts the FASB 2026 meta module (traits,
   class-subclass, dimensional equivalents) covers.
2. **Section matching.** How many filer sections (presentation networks: statements, notes, tables,
   details) can be matched to a standard section of FASB us-gaap 2026, SRT 2026 or, for IFRS filers,
   the IFRS Accounting Taxonomy 2025, and so how many facts, custom ones included, gain a standard
   section as context.

## Headline figures

| Form | Custom share of numeric facts | Custom numeric facts in a matched section | All numeric facts in a matched section |
|---|---:|---:|---:|
| 10-K | 13.5% | 82.1% (83.0% with srt concepts in the key) | 86.9% |
| 10-Q | 12.2% | 81.9% | 85.6% |

Matching by concept overlap alone places 26% of 10-K custom numeric facts (21% for 10-Q); adding
statement titles, the note's standard text block and inheritance from the parent note brings it to
82%. 20-F filers define 28.4% of their numeric facts themselves; US GAAP 20-F filers place 79.0% of
custom numeric facts, IFRS filers 64% with a text-block map learned from filings (50% without it). 

## Contents

| Folder | What it holds |
|---|---|
| `results/custom-concepts/` | Custom share of facts, members and axes; FASB meta coverage. `aggregate.md` explains every column; `by-form.csv` has every form type. |
| `results/section-match/fasb/` | US GAAP filers against FASB us-gaap 2026. `aggregate-final.md` is the readable summary; the `-a`, `-b`, `-c` CSVs are the three matching variants (C is the headline); `c-unaligned-titles-final.csv` lists the section titles left unmatched. |
| `results/section-match/ifrs/` | IFRS filers against IFRS 2025 (v1). |
| `results/section-match/ifrs-v2/` | The same with a text-block → topic map learned from filings: learned on one half of the filings (even sha1 of accession), evaluated on the other. `learned-table-ifrs-v2.csv` shows each text block's votes, `agreement-ifrs-v2.json` the held-out agreement. |
| `results/section-match/srt/` | SRT pass: srt concepts in the matching key (S0), plus SRT 2026's 46 sections (S1), for US GAAP and IFRS filers. |
| `results/section-sample/` | Every section of a 5% sample of filings (sha1(accession) mod 20 = 0), with score, margin, best and runner-up topic, grade and route. `sections-sample-ifrs.csv` is in git; `sections-sample-final.csv` (88 MB) is in release [census-2026-12-sec](https://github.com/hermfischer-xb/xbrl-semantics/releases/tag/census-2026-12-sec), zipped. |
| `scripts/` | The census code; see [`scripts/README.md`](scripts/README.md) to rerun it. |

## Reading the numbers

- Facts are counted as reported, without deduplication; "numeric" includes nil values.
- "Custom" means the namespace is the target namespace of a schema inside the filing's zip.
- A section matches a standard section by one of four routes: concept overlap (strong = score at
  least 0.6 and at least twice the runner-up), statement title (US GAAP only), the note's standard
  text-block concept, or inheritance from the parent note. The route is recorded per section in
  `results/section-sample/`.

## Caveats

- The figures measure how many facts can be placed in a standard section, not how often the
  placement is right. Agreement between independent routes stands in for an answer key (95% between
  statement titles and concept overlap; for the learned IFRS map, 77% of held-out notes agree).
- Concept-overlap matching counts us-gaap concepts by local name across taxonomy years; names
  missing from the 2026 taxonomy are about 0% of this 2024–2026 corpus.
- Section categories come from the filer's role definition ("Statement", "Disclosure", suffixes such
  as "(Tables)" or "(Details)"). Nested suffixes such as "(Narrative) (Details)" are not stripped, so
  a few detail sections are counted as notes.
- Unmatched sections are mostly SPAC topics (warrants, trust account, private placement),
  organisation and business-description notes, and sections for SEC taxonomies (cyd, ecd) that have
  no FASB section.
- IFRS statement sections match by title type only; IFRS note networks do not hold their own text
  block, which is why the learned map matters there.
- Per-filing result files (50–125 MB each) are not included.

## SRT pass, in brief

Putting srt concepts into the matching key (S0) is a small gain, mostly from S-X schedules: 10-K
notes matched 87.7% → 89.0%, custom numeric facts in a matched section 82.1% → 83.0%; 10-Q
unchanged. Adding the SRT sections themselves (S1) adds nothing for US GAAP filers: each SRT section
has a FASB twin holding the same srt concepts, so the two tie and the FASB one is taken. For IFRS
filers, which have no twins, 231 sections match an SRT section, moving the row figures by at most
0.3 points.
