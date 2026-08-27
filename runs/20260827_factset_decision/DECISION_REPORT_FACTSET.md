# Bloomberg vs FactSet — Decision Report

**Date:** 2026-08-27 · **For:** Arjun Divecha
**Method:** the same 31-category code-level inventory used for the Datastream pass, mapped against
FactSet by six parallel deep-research streams (PA/PORT, API architecture, pricing, macro/EM,
derivatives tail, equities/PIT). Every claim below is labeled for verification status.
**Companions:** `COMPARISON_SCAFFOLD.md` (three-way table), `MASTER_INVENTORY.md`,
`../20260827_datastream_decision/DECISION_REPORT.md`, `../20260827_datastream_decision/NEGOTIATION_STRATEGY.md`

---

## Bottom line

**Stay with Bloomberg. FactSet costs more than Bloomberg for your specific usage and covers less
of it.** That is a stronger and cleaner verdict than the Datastream pass produced, and it rests on
two findings rather than a judgment call:

1. **Cost inverts against you.** Bloomberg bundles desktop API access into the $31,980. FactSet
   licenses data feeds separately. Your usage is API-dominant, so you land in FactSet's expensive
   configuration: **$40,000–$65,000/yr with a feed licence** versus **$22,000–$38,000** without one
   you can't do without. A real contract — DHS, feed + terminal — annualises at **$54,037**.
2. **The two alternatives fail in opposite places, and your usage spans both.** FactSet is better
   than Bloomberg on equities and point-in-time work. Datastream is better than FactSet on rates
   and derivatives. Neither covers the union — and the union is what you actually run.

Bloomberg's value is not that it wins any single category. It is that it is the only place holding
**all** of them under one subscription, at a price below the loaded FactSet configuration.

---

## The core finding: opposite failure profiles

| | Datastream | FactSet |
|---|---|---|
| Equities, PIT, estimates, analytics | ❌ fails (12 categories, no PORT) | ✅ **wins — beats Bloomberg on PIT fundamentals** |
| Rates, credit, FX derivatives | ✅ relatively strong (CDS, 6 futures roll rules) | ❌ **fails badly (no CDS, no FX vol, no index OAS)** |
| Macro breadth | ✅ core strength | 🟡 own collection, decent nationals, thin consensus |
| Portfolio analytics | ❌ none | ✅ **exceeds PORT — fully programmatic** |
| Price for an API-dominant single user | ~$20k+, unverified | **$40–65k — more than Bloomberg** |

## What FactSet genuinely wins (verified)

- **Point-in-time fundamentals — better than Bloomberg.** `/factset-fundamentals/v2/point-in-time`
  returns interval-versioned vintages with `pitStart`/`pitEnd`, flags each value Preliminary or
  Final, and a `/periods` endpoint reports when each period was first published *and superseded*.
  Bloomberg gives one `FUNDAMENTAL_PUBLIC_DATE` timestamp. Restatement tracking is native here.
- **Daily consensus estimates history** — `rolling-consensus` with FY1/FY2 pinning, frequency
  defaulting to daily, coverage since 1999. Exactly what Datastream failed.
- **Portfolio analytics that exceed PORT** — Brinson-Fachler plus *simultaneous* risk-based
  attribution, a choice of risk models (FactSet, Axioma, Barra, Northfield), and — decisively —
  the whole workflow driven by REST API. PORT is GUI-only. Positions push daily via the OFDB or
  Model Portfolio APIs from your existing Python.
- **API architecture** — REST at `api.factset.com`, OAuth2. A **"Production User" subscription
  class exists**, so server/cloud deployment is a *priced tier*, not a licence violation. That is
  the categorical opposite of Bloomberg's desktop tether. Standard DataFeed exists specifically to
  load content into your own database.
- **Formula API is a genuine BQL analogue** — FQL time-series plus cross-sectional screening with
  ad-hoc universes, and "ICSF" which iterates cross-sections across a date range explicitly for
  backtesting. It even accepts **Bloomberg tickers as input** and translates them.
- **GICS** via GICS Direct with history (no forced move to ICB/RBICS), **ETF flows/AUM/NAV**, and
  clean **symbology** (CUSIP/ISIN/SEDOL/LEI with `asOfDate` history endpoints).
- Rate limits are a non-issue: 10–25 req/s means your 2,373 hits/day is **~4 minutes of traffic**.

## What FactSet loses — the blockers

Evidence quality here is unusually high: the research enumerated FactSet's **full public sitemap
(975 URLs, 407 marketplace products)** and cloned **all 163 OpenAPI specs**. Near-exhaustive for
anything reachable by API or feed. (Workstation-only content was not visible — a real caveat.)

| Category | Finding |
|---|---|
| **Sovereign CDS** (ASADO daily) | ❌ Absent from 407 products and 163 specs. CDS appears only as an instrument type you *supply* to a valuation engine. Datastream carries 127 sovereign series; FactSet carries none. |
| **FX vol surfaces** (ASADO stress layer) | ❌ Implied vol exists only for listed options, OPRA US only. No ATM/RR/BF for any pair. The Fenics OTC deal began 2023, real-time/tick, Tick History ~13 yrs — no path to daily 2006+. |
| **Credit index OAS** (Early Warning) | ❌ The Benchmarks API has **no OAS, spread, or duration field at all**. Security-level OAS only, from 2010. And FactSet carries ICE indices as *data management* — the client holds the ICE licence, so **FactSet is not a route around ICE restrictions.** |
| **CDX/iTraxx on-the-run** | ❌ Absent from catalog and all specs. |
| **OIS/IRS 10Y swaps, 18 ccy** (ASADO) | ❌ Not documented anywhere. |
| **ECFC calendar-year consensus** (ASADO daily loop) | ❌ FactSet's consensus is per-release, *event-level* — not calendar-year. Consensus Economics was bundled in 2009 and is absent from the current supplier roster. |
| **Eco-release history** (Economic Surprise Lab) | 🟡 Fields exist (actual/consensus/surprise/timestamp, 65 countries) but coverage is **"Rolling 30 Days"** with a 90-day max range per request. Nothing supports history to 1990. Whether `consensus` is a survey *median* is undocumented. |
| **Exchange foreign flows** KR/TW/TH/PH/ID | ❌ No documented product. |
| **Aggregate US short interest** | ❌ S3 Partners passthrough is security-level; no aggregate NYSE/US-total series. |
| **Hedge-fund universe + returns** (13F) | ❌ Confirmed absent across the entire API catalog. Ownership is 13F holdings, not performance. |
| **Futures continuous series** (GDM) | ⬜/❌ No historical futures price API in any of 163 specs. Grep for `rollingFuture\|continuous futur\|roll convention\|frontMonth` → **zero hits**. Datastream documents six selectable roll rules; FactSet documents none. |
| **Sovereign ratings history** | 🟡 S&P only, and the feed's **history starts 2010 (16 yrs, short of your 20)**. No direct Moody's feed; **Fitch absent from the supplier roster entirely.** |
| **Russell PIT membership to 1996** | 🟡 RUSSELL family carried and dated constituents work, but depth to 1996 undocumented and FTSE Russell is likely a separate licence line. |
| **Delisting semantics** | ⚠️ 180,000+ active *and inactive* securities, but no delisting-reason or delisting-return field found in public docs. **The largest silent-bias risk** — demand a test extract. |

## The economics, laid out

| | Bloomberg (today) | FactSet (API-dominant config) | Datastream |
|---|---|---|---|
| Annual cost | **$31,980** (verified) | **$40k–65k** with feed licence (inferred from federal contracts) | ~$20k+ (unverified, Workspace + add-ons) |
| API access | **Bundled** | **Separately licensed** — the crux | Included |
| Categories covered (of 31) | 31 | ~18, with 11 hard failures | ~17, with 12 failures + no PORT |
| Portfolio analytics | PORT (GUI-only) | **Better** (programmatic) | None |
| Quota transparency | ❌ undisclosed monthly cap | ❌ units/points budget, contract-negotiated, not public | ✅ 10M/mo, self-metered |

Best verified FactSet seat anchor: **$23,646/user/yr** (US Treasury, "premium workstations for up
to 7 users"). Note that is *before* PA, risk models, economics feeds, and the data feed — every one
of which is a separate line item. The Executive Office of the President renewed FactSet at
**exactly $24,000 two years running (0% uplift)**, which is useful counter-evidence that FactSet
renewals need not escalate.

**Note the quota point.** You would not escape opaque quotas by moving to FactSet — you would swap
Bloomberg's undisclosed monthly unique-securities cap for FactSet's undisclosed units/points budget.
Only Datastream publishes a number (10M datapoints/month).

---

## Verdict and what to do

**Stay with Bloomberg**, and treat the two studies as what they are: a completed, honest survey
establishing that your requirement is Bloomberg-shaped. Your usage spans the exact union — 34-country
macro panel, sovereign CDS and FX vol, credit index OAS, US equity PIT, and portfolio analytics —
that no single competitor covers.

**Still get the FactSet quote.** Three reasons, all real:
1. It is the external price anchor your Bloomberg negotiation currently lacks — the research found
   no verified FactSet or Capital IQ per-seat figure anywhere public.
2. It settles the questions no public source can (below).
3. If your work ever shifts decisively toward US equities and away from the macro/derivatives
   panel, FactSet becomes the better platform — genuinely better, not merely cheaper. Knowing the
   number now dates the option.

**Timing:** FactSet's fiscal year ends **August 31** (verified — FY2025 10-K covers the period
ending 2025-08-31), and their contracts cluster on a September 1 start. The ideal negotiating
window is May–July for a Sept 1 start; late-Q4 quota pressure is live *now*, so a call this week is
still worth making for the quote itself.

**For the Bloomberg negotiation:** this strengthens your *understanding* and weakens your bluff.
You now know your walk-away is expensive, so do not threaten to leave. Follow the strategy already
written: rate lock (justified by the verified "prevailing rates then offered" renewal clause), the
60-day notice discipline, stripping ancillaries, and the written use-case blessing. What you may
truthfully say is that you have completed technical assessments of both major alternatives — which
is impressive, accurate, and requires disclosing no conclusions.

## Questions only FactSet can answer

1. **Minimum viable bundle for ONE user**: workstation seat + PA + PA Engine API + OFDB/Portfolio
   API — itemised.
2. **Standard DataFeed / API licence minimum**, and whether it is purchasable standalone. *This
   single number decides the cost comparison.*
3. **Numeric units/points and daily API limits**, in writing.
4. **Data-usage rights in contract text**: server execution, retained storage/databasing, and
   whether managing your own capital is "internal use."
5. Is Open:Risk with a FactSet equity model included or separately licensed?
6. Russell 1000/3000 constituent history depth, and whether FTSE Russell needs its own licence.
7. **Delisting treatment** — delisting date/reason fields, and whether a delisting return is
   embedded in `totalReturn`. Ask for a test extract on 20 known 2000–02 and 2008–09 delistings.
8. Any Workstation/Data Navigator CDS spread history, and its source.
9. Whether ICE BofA index OAS is deliverable through FactSet today, and under whose licence.
10. Continuous-futures roll methodology — is it documented and user-selectable?
11. PIT *vintage* archive start date (distinct from the 1963 raw-history start).
12. Economics: resolve the "10+ yrs" tag versus "start < 2000" conflict, and whether PMI is
    included or separately priced.

## Trial acceptance test

If a trial happens, two API calls settle more than any further desk research:
`/meta/series?category=INTEREST_RATES` and `/meta/events?type=indicators` — these definitively
resolve sovereign yields, policy rates, and eco-release coverage. Then test: a Brazil sovereign
CDS series (expect fail), USDKRW 1M ATM vol (expect fail), US HY index OAS from 1994 (expect fail),
Russell 3000 constituents for May 1996 (expect unknown), AAPL PIT fundamentals with vintages
(expect pass, and better than Bloomberg), and a WTI continuous series with a specified roll rule
(expect undocumented).

---

*Verification honesty: verdicts marked ✅/❌ trace to FactSet's own OpenAPI specs, marketplace
catalog, SEC filings, or federal procurement records. 🟡/⬜ items are explicitly unresolved. All six
research streams ran with the session's web-search budget exhausted, so they rest on primary-source
retrieval and are systematically strong on FactSet's documented feed/API surface and weak on
Workstation-only content and practitioner anecdote. Pricing ranges are inferred from federal
contracts, not quoted.*
