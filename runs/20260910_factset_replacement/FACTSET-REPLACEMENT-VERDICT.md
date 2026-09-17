# Can FactSet replace the Bloomberg dependency — and what would it cost?

**Date:** 2026-09-10 · **For:** Arjun Divecha
**Method:** two parallel audits. (1) A 14-agent read-only sweep of every repo under `A Working/` and
`A Complete/` producing a corrected inventory of what is actually pulled from Bloomberg, each cluster
adversarially verified against the cited `file:line`. (2) A 15-agent deep-research pass on FactSet
capability per data category and on price, sourced from FactSet's own OpenAPI specs and product
catalog, SEC filings, US federal procurement records, and practitioner sources — then attacked by
three adversarial verifiers (coverage, pricing, strategy-owner). No Bloomberg session was opened; the
audit cost zero quota by construction.

**Companions in this directory:**
- [BLOOMBERG-DATA-INVENTORY.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/BLOOMBERG-DATA-INVENTORY.md) — the full corrected inventory (41 repos, 159 repo×item rows, 21 categories)
- [bloomberg_dependency_inventory.parquet](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.parquet) (canonical) + [xlsx twin](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.xlsx)
- **Prior art this pass builds on:** [MASTER_INVENTORY.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260827_factset_decision/MASTER_INVENTORY.md) and [DECISION_REPORT_FACTSET.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260827_factset_decision/DECISION_REPORT_FACTSET.md) (2026-08-27); [FACTSET-MIGRATION.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/Bloomberg%20Leak%20Audit/FACTSET-MIGRATION.md) (2026-09-04)

---

## Bottom line

**No — FactSet cannot replace it, and it would probably cost more than Bloomberg anyway.**

Two independent findings, both pushing the same way:

1. **FactSet is missing eight categories you actively use, with no workaround.** Sovereign CDS as a
   daily history, FX vol surfaces (ATM / 25Δ risk-reversal / butterfly), credit index OAS
   (`LF98OAS`/`LUACOAS`), the hedge-fund universe *with returns*, ECFC calendar-year consensus,
   exchange foreign-flow series, aggregate US short interest, and delisting date/reason/return.
   Each is documented as absent — not "undocumented", absent — from FactSet's own 163-spec OpenAPI
   corpus and ~400-product catalog.

2. **The price is not the saving you might expect.** FactSet publishes no list price anywhere — no
   rate card, no GSA schedule, no marketplace listing. The defensible band for *your* configuration
   (single seat, API-dominant) is **$35,000–$65,000/yr** if a data-feed entitlement is required,
   against your **$31,980/yr** Bloomberg seat that already bundles BLPAPI. Two of three pricing
   research streams independently landed above your current cost.

**The prior 2026-08-27 study reached the same verdict.** This pass did not overturn it. It made the
coverage case *worse* (three categories the prior study credited turn out thinner on inspection) and
sharpened the price case.

---

## What you actually get from Bloomberg

41 repos carry a dependency; ~15 are live or recently live. The load-bearing ones:

| Repo | Status | What it pulls |
|---|---|---|
| **Global Data Mart** | active, manual cohorts | The ingest layer — research-vintage prices/fundamentals/announcements, R3000 PIT panels, futures, US macro. 6,784-name vintage; 11,011-name R3000 union; 63 futures roots |
| **ASADO** | active, daily loop | 34-country macro panel — sovereign yields, CDS, ratings, ECFC consensus, FX vol, ETF flows, eco surprises. 1,047 daily / 1,109 monthly series |
| **Early Warning** | active, weekly | HY/IG OAS, NYSE + total short interest, VIX term structure |
| **Visual Pattern Genre** | active, monthly cron | PIT Russell 3000 membership + survivorship-free OHLCV (11,011 names) |
| **200-week-quality** (live book) | active, annual rebalance | PIT R1000 membership, 9 fundamental fields, weekly prices, index TR |
| **Master Database Excel workbooks** | active, manual | The shared T2 pull surface — ~1,292 BDH + 204 BDP live Terminal formulas over 34 countries |
| **13F / WSH / LifeCycle / ESL / BloomEconomicBook** | dormant | One-off backfills; 13F's hedge-fund universe is the notable live-capable one |

The hardest-to-replace items, ranked: PIT Russell membership → ECFC daily consensus → BQL sovereign
ratings history → eco-release survey medians → `LF98OAS`/`LUACOAS` → hedge-fund universe → PIT
fundamentals → `BEST_*` estimates → FX vol surfaces → exchange foreign flows → ETF flow/short-interest
fields → PORT.

---

## FactSet, category by category

### Transfers — genuinely, sometimes better than Bloomberg

| Category | Verdict |
|---|---|
| **13F / institutional ownership** | Real and deeper. Positions with transaction type and period-of-measure; fund holdings since 1999 |
| **PIT fundamentals with vintages** | `/factset-fundamentals/v2/point-in-time` gives `pitStart`/`pitEnd` interval versioning and a Preliminary/Final flag — structurally richer than Bloomberg's single `FUNDAMENTAL_PUBLIC_DATE`. **But** the PIT *archive start date* is unpublished; the vendor page advertises only 1979/81 raw history, and PIT-vintage depth ≠ raw-history depth |
| **Symbology** | Clean. CUSIP/ISIN/SEDOL/LEI/ticker with `asOfDate` history endpoints, resolving dead CUSIPs. FIGI is **not** available as an output type |
| **GICS history** | Available via GICS Direct — no forced move to RBICS — but explicitly a paid add-on with undocumented depth |
| **ETF flows / AUM / NAV** | Covered by the Funds v3 API |
| **FX forwards & NDFs** | Native, WM/Reuters-sourced, 80+ currencies, 11 forward periods |
| **API architecture** | The categorical win: REST at `api.factset.com`, OAuth2, and a **"Production User" tier** — server/cloud deployment is a priced tier, not a licence breach. Bloomberg tethers you to a desktop |
| **Formula API / FQL** | A real BQL analogue. `/cross-sectional` with ICSF iterates a screening formula across dates explicitly for backtesting, and accepts Bloomberg tickers as input. **Caveat:** Bloomberg symbol resolution is *not* included for Production Users, and is unavailable in batch — so the backtesting path, which is batch-only, cannot use it |

### Partial — works, but not a drop-in

- **Daily equity OHLCV.** Documented daily history on the modern Global Prices API floors at **2006**;
  you need 1996. The legacy Prices API may reach further but documents no coverage start. Delisted names
  *are* in the universe (180,000+ active and inactive), but **no delisting date, reason, or delisting-return
  field exists anywhere** — the single largest silent-bias risk for any backtest rebuilt on it.
- **Consensus estimates.** All five `BEST_*` analogues exist with daily frequency and fiscal-year pinning.
  But the look-ahead-free product is **Point-in-Time Consensus, which starts 2009** — not the 1999 of the
  traditional database — and the default consensus window is a structural 100 days. FactSet's own study
  finds 2.5–6.2% of names diverge under PIT vs input-date consensus. A model trained on `BEST_` levels must
  be **recalibrated, not spliced**.
- **Macro / sovereign curves.** Interest rates are a first-class economics category, but the specific
  34-country × 2/5/10/30Y × daily matrix is not documented anywhere; "constant maturity" returns zero hits
  across all 163 specs. Breakevens have no documented route.
- **Index membership.** `/factset-benchmarks/v1/constituents` takes a `date` parameter, so PIT
  membership is structurally available — but **earliest available date is unpublished for both Russell and
  S&P**, each index family is a separate entitlement, and the endpoint is one index per request (≈360 calls
  per index for monthly 1996→2026).
- **Futures.** The prior "no futures API" finding was refuted — Real-Time Futures API v4.0.0 does model
  rolling futures with documented roll rules. But it is a real-time/reference product for wealth portals
  with **no documented historical archive**, and continuous-futures price history back to 1990 is not
  available.

### Blocked — no FactSet equivalent

| Category | What's lost |
|---|---|
| **Sovereign CDS** (5Y/1Y, 20 countries, daily) | Only real-time Level-1 *index* coverage (Markit CDS Indices L1). No single-name sovereign spread history. The S&P/Markit relationship on FactSet is evaluated **bond** pricing, not CDS |
| **FX vol surfaces** | Absent entirely. Implied vol exists only for listed options, OPRA/US only. No ATM, RR, or BF for any pair. The Fenics deal began 2023 with 13+ years of tick history — no path to a daily 2006+ surface |
| **Credit index OAS** | No OAS/spread/duration field anywhere in the Benchmarks API. Security-level OAS exists only from 2010. **And FactSet is not a route around ICE's licence** — the client holds the ICE licence; FactSet is the conduit |
| **Hedge-fund universe with returns** | Confirmed absent across the entire catalog. Ownership is 13F *holdings*, not performance. The only surface is a SPAR peer-universe category sourced from Nasdaq eVestment — a third-party subscription |
| **ECFC calendar-year consensus** | FactSet consensus is per-release, event-level — not calendar-year |
| **Exchange foreign flows** (KR/TW/TH/PH/ID) | No documented product |
| **Aggregate US short interest** | Security-level only (S3 Partners passthrough). No `NYSINYSE`-equivalent aggregate series |
| **Delisting semantics** | No date, reason, or return field in 163 specs |

**The three adversarial verifiers all pushed coverage *down*, not up.** They found the PIT fundamentals
and 1999-consensus claims overstated, and re-verified that the "changed since prior" IRS/OIS and CDS-index
coverage is **real-time Level-1 only** — not the documented daily history reaching 2006 that you need.

---

## The price

**FactSet publishes no list price.** Its pricing page says only "Contact us." There is no GSA schedule,
no G-Cloud listing, no published rate card — the AWS Marketplace listing is free. Every figure below is
an *anchor from verified federal procurement records*, not a quote.

### Verified anchors (actual dollars paid)

| Buyer | Scope | Annualised |
|---|---|---|
| US Treasury OCC | "Premium workstations for up to 7 users" | $23,646/user/yr (3.0%/yr escalator) |
| Executive Office of the President | Subscription, 2 consecutive years | $24,000/yr — **0% uplift both years** |
| Department of Justice | 2-user web portal | $12,000/user/yr |
| Treasury | **One** dataset feed (Revere Supply Chain), standalone | $27,851 → $31,346/yr |
| Treasury | One dataset feed, standalone | $50,000/yr |
| **DHS/CISA** | **Data feed + terminal** (the shape that matches you) | **$54,037/yr** |
| SEC | Ownership + SharkRepellent + ETF feeds | $135,171 → $152,137/yr |
| SEC | Global market pricing data | $490,000 yr-1 (+5%/yr) |

### Your configuration

| Scenario | Annual | vs your $31,980 |
|---|---|---|
| **A — Desktop-anchored**, core content, API bundled with the workstation seat | $15,000–$28,000 (point est. ~$18–22k) | **Cheaper** |
| **B — API/feed-dominant** (Standard DataFeed / Production User) — what your usage actually needs | **$35,000–$65,000**, central ~$40–55k | **More expensive** |
| **C — Scenario B all-in**, adding ~50% implementation/support and exchange-fee passthrough | plausibly $50,000–$90,000+ | **Materially more expensive** |

**Which scenario applies is the single open question** — and it turns on whether FactSet will cover a
local single-user Python pipeline under the workstation's bundled API entitlement (Scenario A), or
requires a Production User / Standard DataFeed licence (Scenario B). One research stream found primary
evidence FactSet *does* bundle API entitlements with a workstation seat and documents a local-workstation
connection mode; another found API priced separately. Both are in FactSet's own documentation. **Only a
quote resolves it.**

The pricing verifier's confidence in the band: **low**. Their words: *"Do not quote $40–65k to anyone;
demand a line-itemised quote for the specific content-set list."*

---

## What I'd actually do

**Keep Bloomberg.** The verdict holds on both axes — capability and cost.

But three things follow from this work, and the first matters more than the vendor question:

1. **The binding constraint is not price — it's the monthly unique-securities cap.** Your last three
   hard stops (2026-06-18, 2026-08-12, 2026-09-02) came from a ~4,000–4,500/mo account-wide cap, not
   from cost. No vendor change fixes that faster than the free-source relocations already tested and
   on file. Early Warning alone is ~510 uniques/mo — about an eighth of the cap — for one breadth
   number that yfinance reproduced to the decimal (66.27% vs 66.27%). Moving OAS to FRED, breadth to
   yfinance, VIX to CBOE and short interest to FINRA costs nothing and buys real headroom.

2. **Get the FactSet quote anyway — as a negotiation instrument, not a migration.** It is the external
   price anchor your Bloomberg renewal currently lacks, and FactSet's fiscal year ends August 31 with
   contracts clustering on a September 1 start, so the May–July window is the one to aim at.

3. **The quiet risk is the one to refuse.** Moving the 200-week-quality fundamental inputs to a
   differently-standardised vendor would *silently* re-score a live ~$5M book — no error raised, no
   exception thrown, just different numbers. Any move is gated on a same-date dual-pull diff of the
   9 live fields and a count of monthly uniques displaced. Neither exists today.

**If your work ever shifts decisively toward US equities and away from the macro/derivatives panel,
this flips.** FactSet is then genuinely the better platform — better PIT fundamentals, better ownership,
cloud-deployable API, programmatic portfolio analytics that beat PORT. It is the 34-country macro panel,
sovereign CDS, FX vol and credit OAS that hold you to Bloomberg.

---

## What a quote must answer

Twelve questions the public record cannot settle. The two that decide the cost comparison:

1. **The Standard DataFeed / API licence minimum**, and whether it is purchasable standalone for a
   single user. *This single number decides Scenario A vs B.*
2. **Whether a local single-user Python pipeline is covered by the workstation's bundled API
   entitlement**, or requires a Production User subscription.

The rest: numeric units/points and daily limits in writing; contract text on server execution, retained
storage, and whether managing your own capital is "internal use"; Russell 1000/3000 constituent history
depth and whether FTSE Russell is a separate licence; **delisting treatment** (demand a test extract on
20 known 2000–02 and 2008–09 delistings); PIT vintage-archive start date; whether ICE BofA index OAS is
deliverable and under whose licence; continuous-futures roll methodology; and per-module prices for PA,
SPAR, risk models and the economics feeds.

**Trial acceptance test** — two calls settle more than any further desk research:
`/meta/series?category=INTEREST_RATES` and `/meta/events?type=indicators`. Then test a Brazil sovereign
CDS series (expect fail), USDKRW 1M ATM vol (expect fail), US HY index OAS from 1994 (expect fail),
Russell 3000 constituents for May 1996 (expect unknown), AAPL PIT fundamentals with vintages (expect
pass), and a WTI continuous series with a specified roll rule (expect undocumented).

The public record has been exhausted as far as it goes. **The remaining uncertainty is not researchable
— it requires a vendor conversation.** If useful, the RFQ is a document I can draft.

---

## Confidence

**High** on the structural findings — what FactSet documents and what it does not. The capability
research enumerated FactSet's own 163-spec OpenAPI corpus and ~400-product catalog and ran exhaustive
negative greps; absence findings are evidence-backed, not assumption.

**High** on the inventory of what you pull from Bloomberg — 57 refuted claims and 33 missed consumers
were corrected, and the verifiers found no fabricated field name or call site surviving.

**Low** on every dollar figure. No FactSet price was obtained because none is public. The bands are
anchored in verified federal awards but inferred to your configuration; the pricing verifier rates the
band's confidence low and flags that the module stack could push a realistic all-in above $90k, or a
tightly-scoped single seat below $25k. **No figure here should be quoted to a vendor or budgeted
against without a line-itemised quote.**
