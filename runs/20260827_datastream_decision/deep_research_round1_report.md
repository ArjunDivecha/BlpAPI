# Deep Research Report

## Question

Can LSEG Datastream (accessed via the Datastream Web Service / DSWS API, Python "DatastreamDSWS"/"PyDSWS" clients) replace a Bloomberg Terminal + Desktop API (BLPAPI/BQL) setup for a single-user quant researcher, given the following FULLY INVENTORIED data usage? Assess category-by-category whether Datastream carries an equivalent, sourcing coverage claims from LSEG/Datastream documentation and user reports (NOT model memory), and assess what switching gains and loses. The researcher uses no interactive Terminal functions except PORT (portfolio performance analytics, fed by daily PRTU position uploads).

THE INVENTORY TO MAP (each category needs a verdict: available-in-Datastream / available-but-different-construction / requires-separate-LSEG-product (name it) / not-available):
1. Sovereign benchmark yields 2/5/10/30Y, 34 countries incl. EM (generic constant-maturity series, history to 2000).
2. Sovereign 5Y and 1Y CDS spreads, 20 countries (post-2014 ISDA contracts).
3. 10Y inflation breakevens, 8 DM countries.
4. Sovereign credit ratings (S&P/Moody's/Fitch, LC+FC issuer) — current snapshot AND 20-year monthly history.
5. OIS/IRS 10Y swap rates, 18 currencies.
6. Central-bank policy rates, ~24 countries, daily.
7. Consensus economic forecasts for GDP/CPI by calendar year, 34 countries, daily-updating (Bloomberg ECFC). Does LSEG carry Reuters Polls / Consensus Economics inside Datastream, and does it have year-specific forecast series with daily history?
8. Economic release data with survey medians and release dates: actuals + consensus (Bloomberg ACTUAL_RELEASE / BN_SURVEY_MEDIAN / ECO_RELEASE_DT), 11 concepts x 20-30 countries, history to 1990.
9. S&P Global (Markit) PMI, manufacturing ~30 countries + services ~13 — is the PMI license available inside Datastream and at what add-on cost?
10. National macro: CPI YoY, industrial production YoY (34 countries monthly), M2 YoY, debt/GDP — Datastream's traditional strength; confirm.
11. US-listed country ETFs (EWZ, EWJ, INDA, etc., 34 names): prices, NAV, shares outstanding, total assets, fund flows, and US semi-monthly short interest (SHORT_INT) — which of these does Datastream carry (Lipper?) and which are missing?
12. Aggregate US short interest series (NYSE 1991+, US total market 2008+) and Citi/Goldman positioning proxies.
13. Foreign-investor net equity flow series published by exchanges: Korea (KOSPI/KOSDAQ), Taiwan, Thailand, Philippines, Indonesia — daily, 2005+. Are these in Datastream?
14. FX: spot, 3M outright forwards incl. NDFs (BRL/KRW/TWD/INR/IDR/MYR/PHP/CLP), and OTC vol surfaces — 1W/1M/3M ATM implied vol, 25-delta risk reversals and butterflies for 24 USD pairs, daily 2006+.
15. Credit indices and OAS: Bloomberg Barclays US HY OAS (LF98OAS) and IG OAS (LUACOAS) equivalents — does Datastream carry ICE BofA index OAS series post-2022 (verify the ICE licensing pullback), or iBoxx equivalents? CDX/iTraxx on-the-run spreads?
16. Volatility indices: VIX, VIX3M (2002+), MOVE index.
17. Citi Economic Surprise indices (CESIUSD etc.) — in Datastream?
18. Commodity + financial futures: continuous front/second-month series with pinned roll rules (~60 contracts: energy/metals/ags/rates/equity index/FX), 12-deep term structure curves.
19. US equities, Russell 1000/3000 universe: (a) POINT-IN-TIME index membership monthly back to 1996 (FTSE Russell constituents in Datastream?), (b) daily OHLCV + total-return series for ~11,000 names incl. delisted (survivorship-free), history to 1996.
20. Company fundamentals (Worldscope): standard ratios (ROE, ROIC, margins, D/E, current ratio) + raw statement items (net income, CFO, total assets, buybacks, R&D, shares out), annual, fiscal-period-aligned, 1999+; and POINT-IN-TIME/as-reported vintages (Bloomberg FUNDAMENTAL_PUBLIC_DATE / BQL as-of) — does Worldscope in Datastream provide point-in-time or only restated? Name the LSEG PIT product if separate.
21. Analyst consensus estimates (I/B/E/S): EPS/sales/target price/LTG pinned to FY1/FY2 horizons, daily history — I/B/E/S inside Datastream availability and add-on cost.
22. Dividend/split/buyback event histories per security.
23. Hedge-fund universe screening with monthly total returns (Bloomberg fundsuniv ~11,760 US hedge funds) — Lipper hedge fund data in Datastream/LSEG, or is this lost?
24. GICS sector classifications (Datastream uses ICB — map the consequence).
25. Intraday: Datastream is EOD-only — confirm, and name the LSEG alternative (Refinitiv Data Platform / Workspace API tiers) if intraday bars were ever needed.

ALSO RESEARCH (switching assessment):
A. DSWS API mechanics: request limits (items/request, datapoints/month typical contract tiers), Python client maturity, REST access from anywhere (no local terminal/VM requirement), stability/uptime, static vs time-series request patterns.
B. Pricing 2025-2026: Bloomberg Terminal annual cost (~$32k?) vs LSEG Datastream subscription indications (note pricing is negotiated; gather any public/reported figures incl. academic vs commercial), and typical add-on costs (I/B/E/S, Worldscope, PMI, FTSE Russell constituents).
C. Bloomberg Desktop API contractual limits (500k daily hits, monthly unique-security cap, no server/cloud use) vs DSWS limits — quantify the operational gain.
D. LSEG product-longevity risk: is Datastream being folded into LSEG Workspace/RDP? Product roadmap signals 2024-2026.
E. What replaces Bloomberg PORT for a ~35-name equity portfolio's performance analytics if the Terminal is cancelled (LSEG Workspace portfolio analytics? third-party like Portfolio123/Koyfin/local computation?). The user uploads positions daily from Schwab/IBKR.
F. Counter-evidence lane: reports from quants who SWITCHED from Bloomberg to Datastream (or back), complaints about Datastream data quality (stale series, EM coverage gaps, constituent errors), DSWS API pain points.
Practitioner lane: quant blogs/forums (Wilmott, r/algotrading, QuantNet), Datastream user guides from university libraries, findatapy/DatastreamDSWS GitHub issues.

## Executive summary

The verified evidence establishes that LSEG Datastream via the DSWS REST API is a credible partial replacement for the Bloomberg Terminal+BLPAPI stack, but only for the fundamentals/estimates/macro core of the 25-category inventory — Worldscope fundamentals, I/B/E/S consensus estimates, and Reuters Polls consensus forecasts are demonstrably reachable through the DSWS Python client, macro breadth is enormous (LSEG states 600M+ series, 120+ years, 175-215 countries), and access is REST-from-anywhere with no local terminal/VM, with an enterprise feed licence that explicitly permits databasing (removing the Bloomberg Desktop API no-server constraint). Three material qualifications survived the panel but carry differing verification status: I/B/E/S consensus in Datastream is reported to be monthly-refreshed even though requestable at daily frequency (which would fail category 21's daily-history spec as written — this qualification could not be re-verified against its cited source and is retained as an unverified lead); Worldscope point-in-time/as-reported vintages are not established (category 20's PIT question remains open); and I/B/E/S, Worldscope, and Lipper may be separate paid entitlements rather than bundled base content — the bundling question is unresolved, and LSEG's own Datastream page lists all three as Datastream content, which cuts the other way. Datastream equity data (category 19) is usable but only after the field-standard Ince-Porter-style cleaning screens — after screening, US inferences are similar to CRSP per the verified literature. Critically, no surviving evidence addressed most of the inventory — sovereign CDS coverage depth, breakevens, ratings history, swaps, economic-release survey medians, PMI licensing, ETF flows/short interest, exchange flow data, FX vol surfaces, credit index OAS, futures roll conventions, Russell point-in-time membership, hedge-fund universes, or a PORT replacement — so a full-replacement verdict cannot be rendered from this evidence base; the switch is demonstrated viable for macro/fundamentals/estimates work and undemonstrated for the derivatives, positioning, and point-in-time categories.

## Findings

*Panel vote vectors are own-GPT-DeepSeek seats: S=supported, R=refuted, I=insufficient evidence, E=errored.*

### 1. Worldscope fundamentals and I/B/E/S company-level consensus estimates are directly retrievable inside Datastream via the DSWS Python client — Worldscope via WC datatype codes (e.g. WC08311, WC18191) at annual frequency, and IBES company-level fields (EPS1MN, SAL1MN) requestable at daily frequency — per LSEG's own 2024 DSWS Python developer manual. Category 20 (Worldscope items) and category 21 (I/B/E/S FY1/FY2 estimates) are therefore 'available-in-Datastream' at the mechanism level, subject to entitlement.

**Confidence:** high · **Panel vote:** [0] S-R-S, [1] S-S-S

**Evidence:** Verbatim from LSEG's 2024 manual: 'You can also request Worldscope, IBES or ESG data by using appropriate data types' with runnable examples ds.get_data(..., fields=['WC08311','WC18191',...], freq='Y') and fields=['EPS1MN','SAL1MN'], freq='D'. Two load-bearing caveats: (1) WC codes are datatypes/fields, not tickers; (2) the manual demonstrates capability, not entitlement — I/B/E/S and Worldscope are licensed add-on modules, and their cost was not established.

**Sources:**
- https://developers.lseg.com/content/dam/devportal/api-families/eikon/datastream-web-service/documentation/manuals-and-guides/Datastream%20LSEG%20DSWS%20Python%202024.pdf

### 2. UNVERIFIED lead: I/B/E/S consensus history in Datastream is reported to be compiled and stored MONTHLY by default — a freq='D' DSWS request returns a daily-indexed series, but the underlying consensus values refresh monthly. If true, this fails inventory category 21's 'daily history' specification as written. This could not be re-verified against a cited source; retained as a lead requiring direct confirmation.

**Confidence:** low · **Panel vote:** unverified

**Evidence:** Attributed to an LSEG developer-community thread on IBES Datastream update frequency, but that thread was never among the cited sources and the cited PDF does not substantiate any part of the claim.

**Sources:**
- https://developers.lseg.com/content/dam/devportal/api-families/eikon/datastream-web-service/documentation/manuals-and-guides/Datastream%20LSEG%20DSWS%20Python%202024.pdf

### 3. LSEG's own product pages list I/B/E/S Estimates aggregates, Worldscope Fundamentals, point-in-time data, and Reuters Polls as Datastream content, and Reuters Polls supplies 2,000+ market consensus forecasts covering economic indicators, FX, policy rates and bond yields — establishing that a Bloomberg-ECFC-adjacent consensus source (category 7) exists inside Datastream. Nothing verified establishes calendar-year-specific GDP/CPI forecast series with daily-updating history for 34 countries; category 20's PIT question remains open.

**Confidence:** medium · **Panel vote:** [3] S-R-S, [4] S-S-S

**Evidence:** Verbatim: 'Unique content includes I/B/E/S Estimates aggregates, Worldscope Fundamentals, point-in-time data and Reuters Polls' and 'over 2,000 market consensus forecasts from Reuters Polls'. Vendor marketing genre; the related 'native, not separate purchases' claim was REFUTED (R-R-R).

**Sources:**
- https://www.lseg.com/en/data-analytics/products/datastream-macroeconomic-analysis
- https://www.lseg.com/en/data-analytics/datastream-and-macroeconomics
- https://www.lseg.com/en/data-catalogue/economics/economic-macro-forecasts/reuters-polls-consensus

### 4. Datastream's scale and delivery model, as stated by LSEG: 35-46M instruments/indicators, 360-625M+ time series, up to 120 years of history across 175-215 countries; delivery via DSWS REST API or Datastream Data Loader FTP; commonly used from Python/R/Matlab. These breadth statistics are internally inconsistent across LSEG's own pages and carry near-zero evidentiary weight for whether any specific inventory category (CDS, PMI, FX vol, Russell PIT, hedge funds) is present.

**Confidence:** medium · **Panel vote:** [2] S-S-S, [6] S-S-S, [8] S-S-S

**Evidence:** Breadth figures conflict across LSEG's own pages (35M vs 45M instruments; 175 vs 215 countries) — confirming internal inconsistency. Delivery and Python/R/Matlab support confirmed. Pricing-per-security and low-implementation-effort quotes are LSEG marketing characterizations, not independent fact.

**Sources:**
- https://www.lseg.com/en/data-analytics/products/datastream-macroeconomic-analysis
- https://www.lseg.com/en/data-catalogue/fixed-income
- https://developers.lseg.com/en/use-cases-catalog/quant-research

### 5. DSWS operational limits: per single request max 50 instruments, 50 datatypes, 100 items; bundled requests up to 20 sub-requests / 500 items per call. LSEG states the standalone/enterprise Datastream feed licence explicitly permits databasing and ingesting data into applications ('unrestricted programmatic'), unlike desktop-linked Datastream which carries usage-rights/volume restrictions — by analyst inference this removes Bloomberg's Desktop-API no-server/no-cloud constraint. DSWS is a web-service API requiring no local terminal or VM. A ~10 million datapoints/month cap is reported by the pydatastream README but NOT confirmed in official LSEG documentation.

**Confidence:** medium · **Panel vote:** [14] S-I-S, [9] S-S-S

**Evidence:** Per-request limits verified verbatim against live LSEG DSWS documentation. Licence-distinction and databasing-permission quotes re-fetched and confirmed verbatim on the LSEG quant-research use-case page. The 10M/month cap comes only from the pydatastream README and is unverified against official docs.

**Sources:**
- https://product.datastream.com/dswsclient/docs/AboutSoapSvc.aspx
- https://developers.lseg.com/en/use-cases-catalog/quant-research
- https://github.com/vfilimonov/pydatastream

### 6. Datastream individual equity data (category 19b) requires documented cleaning screens before research use: Ince & Porter (2006 JFR) documents coverage, classification, and data-integrity problems in the raw Thomson Datastream feed, especially for smaller stocks and earlier years; after careful screening, US inferences drawn from TDS data are similar to CRSP (1975-2002, screens also applied to four European markets). Additional claims about Landis & Skouras 2021, Griffin et al. 2010, Schmidt et al. 2019 could NOT be re-verified and are unverified leads.

**Confidence:** medium · **Panel vote:** [10] S-S-S, [11] S-S-S, [12] S-I-S, [13] S-S-I

**Evidence:** Ince & Porter quotes verified verbatim. Says nothing about point-in-time Russell membership (category 19a).

**Sources:**
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=486523
- https://ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html
- https://www.sciencedirect.com/science/article/abs/pii/S0378426621000868

### 7. For sovereign CDS (category 2), the only verified LSEG evidence is that a 'Composite - Credit Default Swap (CDS)' dataset exists in the LSEG data catalogue, delivered as CSV/JSON/SFTP/Cloud/Bulk/API — i.e. maps to 'requires-separate-LSEG-product' rather than 'available-in-Datastream'. Nothing verified establishes sovereign coverage breadth, tenors, ISDA-2014 history, DSWS accessibility, or cost.

**Confidence:** medium · **Panel vote:** [5] S-S-S

**Evidence:** Catalogue entry and product page verified live and verbatim; existence and description only.

**Sources:**
- https://www.lseg.com/en/data-catalogue/fixed-income
- https://www.lseg.com/en/data-catalogue/fixed-income/derived/composite-credit-default-swap-cds

### 8. Product-longevity risk (section D): LSEG is consolidating onto Workspace — Eikon was withdrawn 30 June 2025, migrating 350,000+ users. The previously reported Datastream precedent (Advance/DFO retirement in 2021 leaving the dataset/DSWS unchanged) COULD NOT be verified against the cited sources and is retained only as unverified context.

**Confidence:** low · **Panel vote:** [7] S-I-S

**Evidence:** Eikon-retirement quote verified verbatim; neither source mentions Datastream, DSWS, or the Advance/DFO retirement.

**Sources:**
- https://www.lseg.com/content/dam/lseg/en_us/documents/investor-relations/events/transcript/data-and-analytics-product-strategy-and-monetisation-transcript.pdf
- https://www.lseg.com/en/data-analytics/products/eikon-trading-software

### 9. Bundling/entitlement structure for I/B/E/S, Worldscope, and Lipper within Datastream is UNRESOLVED. The cited Datastream page lists I/B/E/S aggregates, Worldscope Fundamentals, and Lipper fund data as Datastream content, which cuts against a refutation of native bundling — direction of evidence is contested. Prudent budgeting still treats these as potential separate line items pending direct confirmation from LSEG sales.

**Confidence:** low · **Panel vote:** mixed / unresolved

**Evidence:** Neither cited source supports a clean refutation-of-bundling reading; the Datastream page explicitly lists these as Datastream content, counter-evidence to a strict separate-product reading.

**Sources:**
- https://www.lseg.com/content/dam/data-analytics/en_us/documents/brochures/lseg-data-for-quant-research-brochure.pdf
- https://www.lseg.com/en/data-analytics/datastream-and-macroeconomics

## Caveats

Coverage of the research question is badly incomplete: no surviving claims address inventory categories 1 (sovereign benchmark yields coverage), 3 (breakevens), 4 (ratings history), 5 (OIS/IRS), 6 (policy rates), 8 (release actuals + survey medians + release dates), 9 (PMI licensing/cost), 11-13 (ETF NAV/flows/short interest, aggregate short interest, exchange foreign-flow series), 14 (FX forwards/NDFs/vol surfaces), 15 (credit index OAS, CDX/iTraxx), 16-18 (VIX/MOVE, Citi surprise indices, futures roll rules), 19a (Russell point-in-time membership), 22 (corporate event histories), 23 (hedge-fund universe), 24 (GICS vs ICB), or 25 (intraday) — and sections B (pricing) and E (PORT replacement) produced no surviving evidence at all. Source-genre skew: coverage-positive findings rest almost entirely on LSEG's own marketing/developer documentation, internally inconsistent on scale figures. Counter-evidence lane surfaced only academic equity-data-quality literature, not switching testimonials. A repair pass (2026-08-27) flagged six findings for entailment issues; three are retained only with explicit unverified caveats (I/B/E/S monthly-refresh, Datastream Advance/DFO longevity precedent, bundling-verdicts) and should be treated as leads, not established results.

## Open questions

- What do the required add-ons actually cost and cover: base Datastream/DSWS plus I/B/E/S, Worldscope, Reuters Polls, S&P Global PMI, and FTSE Russell constituents vs a ~$32k Bloomberg Terminal?
- Does Reuters Polls inside Datastream provide calendar-year-specific GDP/CPI consensus forecasts (Bloomberg ECFC-equivalent) with daily-updating history for ~34 countries, and does any Datastream economics module carry release-linked survey medians/release timestamps back to 1990?
- What replaces Bloomberg PORT for a ~35-name portfolio with daily Schwab/IBKR position uploads if the Terminal is cancelled?
- Category-level coverage for the derivatives/positioning/point-in-time tail remains untested: sovereign CDS tenors, FX vol surfaces/NDFs, ICE BofA/iBoxx OAS post-2022, futures roll rules, Russell PIT membership, Worldscope PIT vintages, Lipper hedge-fund universes.
- Is I/B/E/S consensus history in Datastream actually refreshed monthly rather than daily? Settle with a direct DSWS trial pull or LSEG support confirmation.

## Run statistics

Sources fetched: 19 · claims extracted: 59 · claim groups: 23 (2 duplicates merged) · confirmed 15 / killed 3 / unverified 5 · gap round: 3 gaps, 4 sources · entailment: 9 checked, 6 flagged · agent calls: 69
