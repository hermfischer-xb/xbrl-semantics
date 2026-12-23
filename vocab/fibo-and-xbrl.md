# FIBO and XBRL

How the Financial Industry Business Ontology (FIBO) relates to XBRL filings and to the graph vocabulary in
this folder, and what adding FIBO to the graph would and would not give.

**In short:** FIBO describes the things of finance: legal entities, ownership and control, securities,
loans, credit facilities, derivatives, markets. XBRL describes what a filer reported about those things,
for which period and unit, in which section of which report. The two meet at the reporting entity, at the
members of instrument and counterparty axes, at cover-page security data and at currencies. They do not
meet at financial-statement line items, which FIBO does not model, or at sections, cubes and networks,
which FIBO has no equivalent for.

## What FIBO models

FIBO is an OWL ontology maintained by the EDM Council, with parts standardised through the Object
Management Group, published under the MIT licence. Counts are from the FIBO source repository at commit
`c1a1fc1` (2026-12-22):

| Domain | OWL classes | Main content |
|---|---:|---|
| SEC (Securities) | 844 | listed and registered securities, equities, debt, classification |
| FBC (Financial Business and Commerce) | 571 | financial instruments, credit facilities, markets and exchanges, regulators |
| FND (Foundations) | 467 | parties, agreements, dates, places, currency amounts |
| DER (Derivatives) | 340 | options, futures, forwards, swaps |
| BP (Business Process) | 265 | securities issuance, IPOs, trade reporting |
| BE (Business Entities) | 216 | legal entities, LEI, corporate ownership and control |
| LOAN, IND, MD, CAE, ACTUS | 507 | loans, indices, market data, corporate actions, contract cash flows |

Basic organisation and legal-entity classes, such as `LegalEntity`, now come from the OMG Commons Ontology
Library (`https://www.omg.org/spec/Commons/`), which FIBO imports.

## What FIBO does not model

- **Reported line items.** The accounting module (`FND/Accounting`) has about a dozen generic classes:
  `OwnersEquity`, `ShareholdersEquity`, `PaidInCapital`, `CapitalSurplus`, `RetainedEarnings`, `Income`,
  `FinancialAsset`, `PhysicalAsset`, `EarningsBeforeInterestTaxesDepreciationAmortization`, `CashFlow`.
  Nothing corresponds to the thousands of US GAAP or IFRS line items such as `Revenues` or
  `OperatingLeaseLiability`.
- **Financial statements and report structure.** There is no balance-sheet, income-statement or
  notes class. The only `BalanceSheet` class is a kind of CDO. There is a generic `Report` class (with a
  report date and reporting party) and a `RegistrationStatementDocument` in the IPO process ontology.
- **The XBRL reporting model.** FIBO has no counterpart to facts with period, unit and decimals,
  to axes and members as a dimensional mechanism, to cubes (hypercubes), or to presentation and
  calculation networks. The repository does not mention XBRL.

So for the questions the [2026-12 SEC census](../census/2026-12-sec/) measured (which section a fact
belongs to, and how custom concepts line up with standard ones across filings), FIBO adds nothing. That
alignment comes from the taxonomy networks in the US GAAP, SRT and IFRS graphs.

## Where they meet

Fact counts are for the two-filing [RDF sample](../neptune/rdf-sample/): Zevia, then Warby Parker.

| XBRL side | FIBO side | Facts |
|---|---|---|
| The reporting entity (`xg:Entity`, identified by CIK) | `cmns-org:LegalEntity`; `fibo-be-le-lei:LegalEntityIdentifier` for an LEI | every fact |
| Monetary units (`iso4217:USD`) | `fibo-fnd-acc-cur:Currency`; ISO 4217 individuals such as `fibo-fnd-acc-4217:USD` | 359 and 476 (54%, 60%) |
| `StatementClassOfStockAxis` members (Class A, Class B, ...) | `fibo-sec-eq-eq:Share`, `CommonShare` | 65 and 74 |
| Credit and debt axes (`CreditFacilityAxis`, `LineOfCreditFacilityAxis`, `LongtermDebtTypeAxis`, `DebtInstrumentAxis`) | `fibo-fbc-dae-dbt:CreditFacility`, `RevolvingLineOfCredit`; `fibo-fbc-fi-fi:DebtInstrument`, `PromissoryNote` | 9 and 23 |
| Of those, members naming a lender | `fibo-fbc-dae-dbt:Lender` (a role a legal entity plays) | 0 and 19 |
| Entity and related-party axes (`srt:ConsolidatedEntitiesAxis`, `dei:LegalEntityAxis`, `RelatedPartyTransactionsByRelatedPartyAxis`) | `cmns-org:LegalEntity`, `fibo-be-oac-cctl:Subsidiary` | 2 and 5 |
| Cover page: `dei:Security12bTitle`, `TradingSymbol`, `SecurityExchangeName` | `fibo-sec-sec-lst:ListedSecurity`, `fibo-fbc-fct-mkt:Exchange`, `MarketIdentifier` | one each |
| Derivative axes (`DerivativeInstrumentRiskAxis` and others) | `fibo-fbc-fi-fi:DerivativeInstrument`, `fibo-der-*` | none |

Facts on any of the instrument, counterparty or entity axes above: 74 of 669 (11%) for Zevia and 98 of
797 (12%) for Warby Parker. The dei taxonomy has a `dei:LegalEntityIdentifier` element, but neither
filing reports it, so an LEI for the entity would have to come from outside the filing. The FIBO
classes cited are at FIBO's Release maturity level unless marked otherwise.

## Example: one kind of instrument, reported three ways

The two filings report a revolving credit facility through different axes and members:

| Filing | Axis | Member |
|---|---|---|
| Warby Parker | `us-gaap:CreditFacilityAxis` | `us-gaap:RevolvingCreditFacilityMember` |
| Warby Parker | `us-gaap:LongtermDebtTypeAxis` | `us-gaap:LineOfCreditMember` |
| Zevia | `us-gaap:CreditFacilityAxis` | `zvia:SecuredRevolvingLineOfCreditFacilityMember` (custom) |

A query on any one member misses the others, and the custom member is filing-local. If all three member
nodes carried a link to `fibo-fbc-dae-dbt:RevolvingLineOfCredit`, one query would find every fact about
a revolving credit facility in either filing. This is the kind of cross-filing join FIBO can add:
across the things facts are about, not across the line items reported.

## By form type

What FIBO could type differs by form. Filing counts and shares are from the
[census by form](../census/2026-12-sec/results/custom-concepts/) (378,658 filings, 2024-01 to 2026-10).

| Forms | What FIBO could type | What to expect |
|---|---|---|
| 10-K, 10-Q, S-1, F-1, S-4 (and amendments) | the entity; cover-page securities and exchange; class-of-stock, debt, credit-facility, derivative and counterparty members | most facts are line items FIBO does not model; in the two sample 10-Ks, 11–12% of facts are on an axis it does |
| 20-F, 40-F, 6-K (IFRS and foreign US GAAP filers) | the same, through `ifrs-full` axes such as `ClassesOfShareCapitalAxis`, `ClassesOfFinancialInstrumentsAxis`, `BorrowingsByNameAxis` | custom axes are more common (5–7% of facts, against 1% for 10-K), so the axis is less often a reliable key |
| 8-K (181,961 filings) | the entity and the registered securities on the cover page, one per class, with symbol and exchange | most 8-Ks carry only cover-page facts, and much of the cover page is about the entity and its securities |
| N-CSR, N-CSRS, 485BPOS, 497 (fund reports and prospectuses) | the fund, its share classes, its largest holdings and their issuers: `fibo-sec-fund-fund:MutualFund`, `FundHolding`, `fibo-sec-fund-civ:FundShareClassUnit` (Provisional) | the closest fit of any form; see below |
| Fee exhibits (EX-FILING FEES, 68,292 filings) | the securities being registered: `fibo-sec-sec-lst:RegisteredSecurity`, by security type | `ffd:OfferingAxis` is a typed dimension (a line number), so there is no member to type; the security type and title are fact values (`ffd:OfferingSctyTp`, `OfferingSctyTitl`) |

**Fund forms.** In one 2025 N-CSRS tailored shareholder report from the census corpus, share-class facts
sit on `oef:ClassAxis` with filer-defined members named by the EDGAR class contract identifier (for
example `C000253848Member`).
Holdings sit on `oef:LargestHoldingAxis` with members named by issuer (`Linde...`, `Microsoft...`).
Industry sectors use standard members. The census finds that 97–98% of standard facts in fund forms carry
a filer-defined member. So in fund reports, nearly every fact is about a fund share class, which FIBO
models, and the member name carries an identifier that links to EDGAR's series and class records.

## Effect of extensions

Filers' own (extension) elements affect FIBO in different ways, depending on what kind of element they are:

- **Custom concepts** (13.5% of numeric facts in 10-Ks) do not matter here. FIBO does not type line items,
  standard or custom. What a fact is about is identified by its axes and members, not by its concept.
- **Custom members** are where it matters. The census finds that 28.5% of standard-concept facts in 10-Ks
  carry a filer-defined member, and 97–98% in fund forms. Instrument and counterparty members often name
  things unique to the filer, such as a particular lender or note issue. In the sample, facts on the axes
  above had a custom member in 9 of 74 cases for Zevia and 48 of 98 for Warby Parker. A custom member
  has no shared node, so a query on standard members misses it.
- **Custom axes** are rare: 1.1% of 10-K facts and 1.0% of 10-Q facts, but about 7% in 20-F and 40-F
  filings and 5% in 6-K filings. For US GAAP filers the axis is nearly always standard, and it usually
  says what kind of thing its members are: anything on `DebtInstrumentAxis` is a debt instrument, whatever
  its member is called. Not always, though: `LineOfCreditFacilityAxis` members are sometimes named after
  the lender (decision 1 below).

So extensions limit how *specific* FIBO typing can be more than whether it can be done at all. From the
axis alone, a custom member can be typed at the level of the axis ("some credit facility"). A more
specific type ("a revolving line of credit", "a lender") needs the member's labels, or for fund classes
the contract identifier. A classification made from labels is an inference. It belongs in its own named
graph, with its method and a score, as the section matches already are, so a query can use it or leave
it out.

## What adding FIBO to the graph would involve

Loading is simple. FIBO is MIT-licensed, so unlike the taxonomy-derived graphs it could be published
here, as its own named graph (for example `https://exbee.dev/id/graph/fibo/<release>`) next to the
US GAAP, SRT and IFRS graphs. The OMG Commons ontologies it imports would load with it.

The mapping is the real work, and these decisions are open:

1. **A member's meaning depends on its axis.** In the Warby Parker filing, `wrby:ComericaBankMember` on
   `LineOfCreditFacilityAxis` names the lender, a party, not an instrument. Typing has to be keyed on
   (axis, member), not on the member alone. Custom members can only be typed through their axis, or
   through their labels.
2. **Shared nodes are kinds, not instances.** In this graph `us-gaap:CommonClassAMember` is one node
   for every filer. It corresponds to the FIBO class `CommonShare`, not to any one company's shares. A
   particular filer's Class A stock is a separate thing, entity × member, which could be its own node
   typed as a FIBO share and linked to the cover-page trading symbol and exchange.
3. **Link strength.** `rdf:type` and `rdfs:subClassOf` make claims a reasoner will act on. `skos:closeMatch`
   or `skos:broadMatch` record a correspondence without them. The looser links fit most axis members.
4. **Codes are not identifiers.** `dei:SecurityExchangeName` values are SEC exchange codes such as `NYSE`,
   not ISO 10383 market identifier codes such as `XNYS`. Joining to FIBO's market identifiers needs a
   lookup table.
5. **No inference in the store.** Amazon Neptune does not run an OWL or RDFS reasoner, so queries over
   FIBO's class hierarchy walk it with property paths (`rdfs:subClassOf*`), or the hierarchy is
   materialised when the graph is loaded.

A first step would be a mapping table for the axes above, a FIBO named graph in the RDF sample, and
the revolving-credit query run across both filings.

## Regulatory context

The US Financial Data Transparency Act joint data standards final rule (Federal Register 2026-12787,
published 2026-06-25, effective 2026-10-01) sets the properties a "schema and taxonomy" must have rather
than naming one. It cites XBRL taxonomies, XML Schema and JSON Schema as existing formats with those
properties, and Inline XBRL as an example of HTML that is machine-readable. Commenters recommended
specific standards, among them FIBO, ACTUS and ISO 20022. The agencies chose not to name specific
formats. For identifiers the rule adopts the LEI, and uses CFI (ISO 10962) for classifying instruments.

## Sources

- FIBO source: <https://github.com/edmcouncil/fibo> (commit `c1a1fc1`, MIT licence)
- FIBO overview: <https://edmcouncil.org/frameworks/industry-models/fibo/>
- OMG Commons Ontology Library: <https://www.omg.org/spec/Commons/>
- FDTA joint data standards final rule:
  <https://www.federalregister.gov/documents/2026/06/25/2026-12787/financial-data-transparency-act-joint-data-standards>
- Sample filings and their graphs: [`../neptune/rdf-sample/`](../neptune/rdf-sample/)
