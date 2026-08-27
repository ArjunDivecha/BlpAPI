# Three-way comparison scaffold: Bloomberg / Datastream / FactSet

Bloomberg and Datastream columns are settled from the 2026-08-27 Datastream research pass
(`../20260827_datastream_decision/`). FactSet column is being filled as the six research streams
report; rows still marked ⬜ are genuinely unresolved, not guessed.

**Status 2026-08-27: COMPLETE.** All six FactSet research streams reported. Residual ⬜ markers
inside filled cells are genuine sub-questions for a trial/sales call, not gaps in the pass.

**Verdict:** the two alternatives fail in *opposite* places. FactSet reverses four of Datastream's
outright failures (PIT fundamentals — better than Bloomberg — daily estimates, GICS, ETF flows) and
replaces PORT with something programmatically superior. But FactSet is materially *worse* than
Datastream on the rates/derivatives tail (no sovereign CDS, no FX vol surfaces, no documented
futures roll conventions) and thin on macro consensus. See `DECISION_REPORT_FACTSET.md`.

Legend: ✅ works as-built · 🟡 different construction / needs check · ❌ fails or absent · ⬜ unknown

| # | Category (consumer) | Bloomberg today | Datastream | FactSet |
|---|---|---|---|---|
| 1 | Sovereign yields 2-30Y, 34 ctry, 2000+ (ASADO) | ✅ | 🟡 | 🟡 INTEREST_RATES category exists; no documented constant-maturity curves |
| 2 | Sovereign 5Y/1Y CDS, 20 ctry (ASADO) | ✅ | ✅ w/ 2010 vendor splice | ❌ absent from 407 products + 163 specs (valuation engine only) |
| 3 | 10Y breakevens, 8 DM (ASADO) | ✅ | 🟡 | ⬜ not documented |
| 4 | Sovereign ratings snapshot + 20y history (ASADO) | ✅ (BQL) | ❌ current only | 🟡 S&P only, feed history **2010+ (16y)**; no Moody's feed, Fitch absent |
| 5 | OIS/IRS 10Y, 18 ccy (ASADO) | ✅ | 🟡 | ❌ not documented anywhere |
| 6 | Policy rates daily, 24 ctry (ASADO) | ✅ | ✅ | 🟡 likely in-core (160+ central banks); series list not public |
| 7 | ECFC consensus GDP/CPI by year, daily (ASADO) | ✅ | ❌ 4yr history cap | ❌ consensus is per-release event-level, NOT calendar-year |
| 8 | Eco releases: actual + survey + timestamp (ESL) | ✅ | ❌ Workspace-only | 🟡 fields yes (actual/consensus/surprise); history **'rolling 30 days'**, 90-day max/request |
| 9 | S&P Global PMI mfg+svc (ASADO) | ✅ | 🟡 licensing unclear | 🟡 licensed passthrough (Markit PMI named supplier); extra fees, no API |
| 10 | CPI/IP/M2/debt-GDP, 34 ctry (ASADO) | ✅ | ✅ core strength | ✅ As-Reported Economics, 176 ctry (add-on feed) |
| 11 | Country ETF NAV/AUM/flows/short int (ASADO) | ✅ | ❌ shares-out unresolved | ✅ Funds v3 /flows /aum /prices; history depth ⬜ |
| 12 | Aggregate US short interest (Early Warning) | ✅ | ❌ no evidence | ❌ S3 Partners is security-level; no aggregate series |
| 13 | Exchange foreign flows KR/TW/TH/PH/ID (ASADO) | ✅ | ❌ → CEIC | ❌ no documented product |
| 14 | FX spot/fwd/NDF (ASADO) | ✅ | ✅ 1950+ | ✅ WM/Reuters 80+ ccy, 11 tenors incl 3M; NDF history ⬜ |
| 14b | FX vol surfaces ATM/RR/BF, 24 pairs (ASADO) | ✅ | ❌ separate product, DDL | ❌ listed-options IV only (OPRA US); Fenics is 2023+ real-time |
| 15 | Credit OAS: LF98OAS/LUACOAS (Early Warning) | ✅ | ❌ unresolved/endangered | ❌ Benchmarks API has NO OAS field; security-level only, 2010+ |
| 15b | CDX/iTraxx on-the-run | ✅ | ❌ post-2010 | ❌ absent from catalog + all specs |
| 16 | VIX / VIX3M / MOVE (Early Warning) | ✅ | 🟡 VIX yes, rest ⬜ | ⬜ Benchmarks API is 'Equity Only'; CBOE/ICE are suppliers |
| 17 | Citi Economic Surprise (ASADO) | ✅ | ❌ | 🟡 CitiFX Macro Indicators notice exists; CESI specifically ⬜ |
| 18 | Futures: 60 contracts, pinned rolls, 12-deep (GDM) | ✅ | ✅ 6 roll rules; depth ⬜ | ⬜ content exists; NO documented continuous series or roll rules |
| 19 | US macro from 1960 (GDM) | ✅ | ✅ | 🟡 As-Reported covers it; '10+ yrs' tag conflicts with 'start <2000' |
| 20 | **PIT index membership R1000/R3000 to 1996** (GDM/VPG/BEB/200wk) | ✅ | ❌ May-2005 wall | 🟡 RUSSELL family carried; depth to 1996 ⬜, licence likely separate |
| 21 | Survivorship-free US equity history 1996+, ~11k names | ✅ | ✅ w/ Ince-Porter screens | 🟡 180k active+inactive; delisting-return/reason ⬜ (bias risk) |
| 22 | Fundamentals: ratios + raw items, fiscal-aligned | ✅ | ✅ (formula diffs) | ✅ WRDS: US 1963+ |
| 22b | **PIT fundamentals vintages** (GDM, LifeCycle) | ✅ (BQL as-of) | ❌ separate product | ✅ **better than Bloomberg** — interval vintages, prelim/final, `/periods` supersession |
| 23 | Estimates FY1/FY2 **daily history** (GDM) | ✅ | ❌ monthly snapshots | ✅ daily consensus, 1999+ — fixes the Datastream failure |
| 24 | Dividend/split/buyback event history (GDM) | ✅ | 🟡 | ✅ /corporate-actions |
| 25 | GICS classification (13F/WSH/200wk) | ✅ | ❌ ICB/TRBC natives | ✅ GICS Direct w/ history (sep. entitlement) |
| 26 | CUSIP/CINS resolution at 45k scale (13F) | ✅ | ✅ (dead CINS ⬜) | ✅ symbology + cusip-history asOfDate; CINS ⬜ |
| 27 | Hedge-fund universe + monthly returns (13F) | ✅ (fundsuniv) | ⬜ Lipper, parity doubtful | ❌ confirmed absent from full API catalog |
| 28 | **PORT portfolio analytics** (the only interactive fn) | ✅ | ❌ none | ✅ **exceeds** — PA + Open:Risk, fully programmatic |
| 29 | API: server/cloud use, databasing rights | ❌ desktop-tethered | ✅ | ✅ "Production User" is a priced tier + SDF for databasing; contract text ⬜ |
| 30 | Quota model | ❌ undisclosed monthly cap | ✅ 10M/mo, self-metered | 🟡 10-25 req/s verified (non-issue); units/points budget metered but **numbers contract-negotiated, not public** |
| 31 | Server-side computation / screening | ✅ BQL | ❌ none | ✅ Formula API: FQL time-series + cross-sectional + ICSF for backtesting; accepts Bloomberg tickers as input |

## Scoring the decision

Datastream failed on **12 categories** and could not do PORT — which is why the Datastream verdict
was "don't switch outright."

FactSet is structurally a much closer substitute than Datastream because it is a
terminal+analytics+data vendor rather than a pure time-series database. The three questions that
decide it:

1. **Does FactSet PA genuinely replace PORT?** (row 28) — if yes, the single hardest blocker in
   the Datastream analysis disappears.
2. **Does FactSet cover the macro/EM tail** (rows 4, 7, 8, 9, 13, 17) — FactSet's reputation is
   equities/fundamentals/estimates, and macro is where it is most likely to be thinner than both
   Bloomberg and Datastream. This is the inverse of the Datastream risk profile.
3. **Is it actually cheaper all-in**, given FactSet's module pricing — and does FactSet's
   willingness to negotiate (unlike Bloomberg) change the economics?

A plausible outcome worth testing explicitly: **FactSet for equities + analytics + API, with the
34-country macro panel backfilled from cheaper sources** (CEIC, DBnomics, national statistical
offices, FRED, OECD/IMF) — since much of rows 6, 10, 19 is public data that Bloomberg is merely
reselling conveniently. That hybrid could be both cheaper and more robust than any single vendor.
