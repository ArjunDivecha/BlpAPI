# Three-way comparison scaffold: Bloomberg / Datastream / FactSet

Bloomberg and Datastream columns are settled from the 2026-08-27 Datastream research pass
(`../20260827_datastream_decision/`). FactSet column is pending the six research streams launched
2026-08-27 and is deliberately left blank rather than guessed.

Legend: ✅ works as-built · 🟡 different construction / needs check · ❌ fails or absent · ⬜ unknown

| # | Category (consumer) | Bloomberg today | Datastream | FactSet |
|---|---|---|---|---|
| 1 | Sovereign yields 2-30Y, 34 ctry, 2000+ (ASADO) | ✅ | 🟡 | ⬜ |
| 2 | Sovereign 5Y/1Y CDS, 20 ctry (ASADO) | ✅ | ✅ w/ 2010 vendor splice | ⬜ |
| 3 | 10Y breakevens, 8 DM (ASADO) | ✅ | 🟡 | ⬜ |
| 4 | Sovereign ratings snapshot + 20y history (ASADO) | ✅ (BQL) | ❌ current only | ⬜ |
| 5 | OIS/IRS 10Y, 18 ccy (ASADO) | ✅ | 🟡 | ⬜ |
| 6 | Policy rates daily, 24 ctry (ASADO) | ✅ | ✅ | ⬜ |
| 7 | ECFC consensus GDP/CPI by year, daily (ASADO) | ✅ | ❌ 4yr history cap | ⬜ |
| 8 | Eco releases: actual + survey + timestamp (ESL) | ✅ | ❌ Workspace-only | ⬜ |
| 9 | S&P Global PMI mfg+svc (ASADO) | ✅ | 🟡 licensing unclear | ⬜ |
| 10 | CPI/IP/M2/debt-GDP, 34 ctry (ASADO) | ✅ | ✅ core strength | ⬜ |
| 11 | Country ETF NAV/AUM/flows/short int (ASADO) | ✅ | ❌ shares-out unresolved | ⬜ |
| 12 | Aggregate US short interest (Early Warning) | ✅ | ❌ no evidence | ⬜ |
| 13 | Exchange foreign flows KR/TW/TH/PH/ID (ASADO) | ✅ | ❌ → CEIC | ⬜ |
| 14 | FX spot/fwd/NDF (ASADO) | ✅ | ✅ 1950+ | ⬜ |
| 14b | FX vol surfaces ATM/RR/BF, 24 pairs (ASADO) | ✅ | ❌ separate product, DDL | ⬜ |
| 15 | Credit OAS: LF98OAS/LUACOAS (Early Warning) | ✅ | ❌ unresolved/endangered | ⬜ |
| 15b | CDX/iTraxx on-the-run | ✅ | ❌ post-2010 | ⬜ |
| 16 | VIX / VIX3M / MOVE (Early Warning) | ✅ | 🟡 VIX yes, rest ⬜ | ⬜ |
| 17 | Citi Economic Surprise (ASADO) | ✅ | ❌ | ⬜ |
| 18 | Futures: 60 contracts, pinned rolls, 12-deep (GDM) | ✅ | ✅ 6 roll rules; depth ⬜ | ⬜ |
| 19 | US macro from 1960 (GDM) | ✅ | ✅ | ⬜ |
| 20 | **PIT index membership R1000/R3000 to 1996** (GDM/VPG/BEB/200wk) | ✅ | ❌ May-2005 wall | ⬜ |
| 21 | Survivorship-free US equity history 1996+, ~11k names | ✅ | ✅ w/ Ince-Porter screens | ⬜ |
| 22 | Fundamentals: ratios + raw items, fiscal-aligned | ✅ | ✅ (formula diffs) | ⬜ |
| 22b | **PIT fundamentals vintages** (GDM, LifeCycle) | ✅ (BQL as-of) | ❌ separate product | ⬜ |
| 23 | Estimates FY1/FY2 **daily history** (GDM) | ✅ | ❌ monthly snapshots | ⬜ |
| 24 | Dividend/split/buyback event history (GDM) | ✅ | 🟡 | ⬜ |
| 25 | GICS classification (13F/WSH/200wk) | ✅ | ❌ ICB/TRBC natives | ⬜ |
| 26 | CUSIP/CINS resolution at 45k scale (13F) | ✅ | ✅ (dead CINS ⬜) | ⬜ |
| 27 | Hedge-fund universe + monthly returns (13F) | ✅ (fundsuniv) | ⬜ Lipper, parity doubtful | ⬜ |
| 28 | **PORT portfolio analytics** (the only interactive fn) | ✅ | ❌ none | ⬜ |
| 29 | API: server/cloud use, databasing rights | ❌ desktop-tethered | ✅ | ⬜ |
| 30 | Quota model | ❌ undisclosed monthly cap | ✅ 10M/mo, self-metered | ⬜ |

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
