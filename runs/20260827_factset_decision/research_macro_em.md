# FactSet macro / EM coverage (deep-researcher agent, 2026-08-27)

Method: search exhausted; worked from FactSet sitemaps, the content API, OpenAPI SDK docs, Wayback.
⚠️ Systematic bias: the FEED/API side is verified; WORKSTATION-only content (where PMI, VIX and
rate curves plausibly live) is exactly what could NOT be seen. University guides, forums and
academic evidence are absent from this pass.

## The backbone (VERIFIED)
FactSet's macro is **its own collection**, not a Datastream/Haver-style licensed aggregation:
- **As-Reported Economics**: 10,500+ series, 176 countries, 40+ concepts, 160+ central banks and
  statistical agencies; daily delivery. Start "in average < 2000" BUT product tag says "10+ yrs"
  (internal conflict — resolve before committing).
- **FactSet Standardized Economics**: ~2,175 cross-country-comparable series, 90+ countries,
  42 indicators.
- **FactSet Economic Events & Estimates**: 65 countries, 45 indicators, 140+ sources.
- **Macrobond** (Global Key Indicators; Pay-As-You-Go 300M+ series) = Open:FactSet PARTNER
  passthrough — "Delivery by Partner".
- Series IDs are source-agency mnemonics (CPIMOM@US, FRBRIFSPPCD90@US) = direct official ingestion.
- ⚠️ Historically FactSet bundled **EcoWin + Consensus Economics + IHS Global Insight** (archived
  2009 page). **NONE of these appears in the current 102-supplier roster or 407-product catalog.**
- **ADD-ON, not bundled**: both economics feeds are separately-listed SDF products with their own
  trial/contact flow; third-party terms state clients "must also pay all fees associated with
  Supplier content."
- API: **FactSet Macroeconomics API** api.factset.com/content/economics/v1 — endpoints
  /as-reported-economics, /economic-events, /event-count, /meta/events, /meta/series; freq D/W/M/Q/Y.
  ⚠️ API v1.0.0, **SDK 0.1.0 — a very immature version number.**

## Per-item verdicts
| # | Item | Verdict |
|---|---|---|
| 1 | Sovereign yields 2/5/10/30Y, 34 ctry | 🟡 PARTIAL/unknown — INTEREST_RATES category exists, but NO product documents constant-maturity benchmark curves by tenor; Global Prices is equities-only. Macrobond the plausible route (INFERRED). **Partial blocker.** |
| 2 | Policy rates, 24 ctry daily | 🟡 LIKELY in-core (sourced from 160+ central banks) but series list not public. Medium conf. |
| 3 | OIS/IRS 10Y, 18 ccy | ❌ Not documented anywhere. ICAP/TP ICAP are listed suppliers so a licensed route may exist (INFERRED). **Blocker.** |
| 4 | CPI/IP/M2/debt-GDP, 34 ctry monthly to 2000 | ✅ IN-CORE (add-on feed). High conf. National Accounts, Govt Finance, Labor, BoP, Foreign Trade across 176 countries. ⚠️ "10+ yrs" tag vs "start <2000" conflict. |
| 5 | ECFC calendar-year consensus GDP/CPI | ❌ NOT FOUND. FactSet's consensus is **per-release, event-level — not calendar-year**. Consensus Economics bundled in 2009, absent now. **Blocker.** |
| 6 | Eco release: survey median + actual + timestamp | 🟡 FIELDS YES, HISTORY NO. /economic-events returns eventDateTime (UTC), actual, prior, consensus, surprise across 65 ctry/45 indicators. BUT coverage table Start Date = **"Rolling 30 Days"**, tag "5+ yrs" — nothing supports 1990. Also **90-day max range per request** → ~140+ paginated calls per filter to backfill. And whether `consensus` is a survey MEDIAN (= BN_SURVEY_MEDIAN) is UNKNOWN. **Blocker for history.** |
| 7 | S&P Global PMI mfg+svc | 🟡 Available as licensed third-party passthrough — "Markit PMI" is a named supplier carrying Markit Economics Ltd's disclaimer + "must also pay all fees". No marketplace product or API → workstation/licensed delivery. Country/sector counts unknown. |
| 8 | Exchange foreign flows KR/TW/TH/PH/ID | ❌ No documented product; KRX/TWSE/SET/PSE/IDX absent from named suppliers (a generic "Global Exchanges" entry exists, so weak evidence not proof). **Blocker.** |
| 9 | Citi Economic Surprise (CESI) | 🟡 PARTIAL. Citigroup Global Markets is a supplier with a dedicated **"CitiFX Macro Indicators"** notice (retrieved; legal notice only, enumerates nothing). CESI specifically: unknown. FactSet's own per-event `surprise` is actual−consensus per release, **not an aggregate index.** |
| 10 | Sovereign ratings current + 20y monthly | 🟡 PARTIAL, **S&P ONLY**. S&P Credit Ratings feed: 400k+ securities, 16k+ issuers, entity type Government (GOV), security type Sovereign (SOV), daily. ⚠️ **"historical feed data back to 2010" = 16 yrs, short of 20.** No direct Moody's feed; **Fitch absent from the supplier roster entirely.** LC vs FC issuer split undocumented. **Partial blocker.** |
| 11 | VIX / VIX3M / MOVE | ⬜ Unknown. CBOE and ICE Data Indices are listed suppliers (entitlement routes plausible) but FactSet Benchmarks API is documented **"Equity Only"**. Nothing documents VIX3M to 2002 or MOVE. |
| 12 | Aggregate US short interest (NYSE 1991+, US total 2008+) | ❌ No aggregate series. Short Interest = **S3 Partners** passthrough, **security-level**. FINRA appears only via a TRACE agreement. **Blocker.** |

## Recommended next step (agent's)
Get a trial entitlement and make two calls: `/meta/series?category=INTEREST_RATES` and
`/meta/events?type=indicators`. Those two responses settle items 1, 2 and 6 definitively.
Nothing public will.
