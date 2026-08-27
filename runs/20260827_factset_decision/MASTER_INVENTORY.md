# Master Bloomberg Data Dependency Map — all repos, 2026-08-27

**Purpose:** the complete inventory of what Arjun actually pulls from Bloomberg, built from
code-level audits of every consuming repo (five subagent sweeps, 2026-08-27), as input to the
Bloomberg-vs-LSEG-Datastream decision.

**Inputs:** inventory_asado.md, inventory_200wk_bloomberggpt.md, inventory_13f_marketto_beb.md,
inventory_sweep.md, inventory_new_repos.md (this directory), plus the bloomberg-skill knowledge
base at ~/.claude/skills/bloomberg-skill/references/.

**Output consumers:** DECISION_REPORT (this directory, written after deep-research completes).

## Consumers and cadence

| Repo | Status | Cadence | What it pulls |
|---|---|---|---|
| ASADO (+ geopolitical fork) | ACTIVE, daily loops | daily + monthly | 34-country macro panel (categories 1–14 below) |
| Early Warning | ACTIVE | weekly | VIX/VIX3M, LF98OAS/LUACOAS, short interest, SPX breadth |
| Economic Surprise Lab | ACTIVE, gated reruns | recurring | eco releases: actual + survey median, 11 concepts × ~25 countries |
| Global Data Mart | ACTIVE, manual cohorts | ad hoc | R3000 PIT OHLCV/fundamentals/estimates, 60 futures, US macro |
| 200-week-quality (~$5M live) | ACTIVE | annual | R1000 membership, 9 fundamental fields, 200wk prices |
| 13F | pulls idle since 07-31 | ad hoc | BQL hedge-fund universe returns, CUSIP resolution, monthly TR |
| WSH / Visual Pattern Genre / LifeCycle | one-off backfills | — | event panels, R3000 PIT OHLCV, BQL PIT validation |
| BloomEconomicBook | dormant | — | R1000 PIT membership 2000–2025, FISCAL fundamentals |
| BloombergGPT keepalive | infra only | 30s ping | connection health (irrelevant to migration) |
| NightWatch | infra only | probe | connectivity |

Measured request volume (master ledger, 2026-08-13→27): ASADO ~29.5k hits, GDM ~6.1k,
keepalive ~50k (trivial pings). Real consumption is far inside the 500k/day cap; the binding
Bloomberg constraints have been the monthly unique-security cap and BQL compute capacity.

## Data categories (the mapping table for the Datastream assessment)

### Macro / rates / sovereign (ASADO family — the heaviest recurring user)
1. Sovereign benchmark yields 2/5/10/30Y, 34 countries, 2000+ (daily 10Y/2Y)
2. Sovereign 5Y + 1Y CDS, 20 countries (D14 contracts), daily
3. 10Y inflation breakevens, 8 DM countries
4. Sovereign ratings S&P/Moody's/Fitch LC+FC — snapshot (RTG_* fields) + 20Y monthly history (BQL rating() via issuerof() on CDS anchors, 33/34)
5. OIS/IRS 10Y swaps, 18 currencies
6. Policy rates daily, 24 countries ("WIRP" label is a misnomer — no probability data used)
7. ECFC consensus GDP/CPI forecasts by calendar year, 34 countries, daily-updating — **Bloomberg-proprietary survey**
8. Eco releases: ACTUAL_RELEASE + BN_SURVEY_MEDIAN + ECO_RELEASE_DT, 11 concepts × 20–30 countries, 1990+
9. S&P Global PMI mfg (~30) + services (~13)
10. CPI YoY, IP YoY (34/34 monthly), M2 YoY, debt/GDP
11. Country ETF layer, 34 US-listed ETFs: PX, NAV, EQY_SH_OUT, FUND_TOTAL_ASSETS, FUND_FLOW, SHORT_INT(+RATIO), creation-unit statics
12. Aggregate US short interest (NYSINYSE 1991+, SIUSTOTL 2008+) + CIEQUSSI/GSPESHRT proxies
13. Exchange foreign-flow series: KR, TW, TH, PH, ID daily 2005+
14. FX: spot, 3M forwards/NDFs (8 NDF roots), vol surfaces V1W/V1M/V3M + 25R + 25B, 24 pairs, 2006+
15. Credit: LF98OAS, LUACOAS (**Bloomberg-owned indices**), CDX/iTraxx GEN
16. VIX, VIX3M (2002+), MOVE
17. Citi Economic Surprise (CESI*)
18. Futures: ~60 contracts, continuous + 12-deep curves, pinned roll grammar; commodity generics CL1/CO1/HG1/GC1/NG1; bond/equity index futures generics
19. US Treasury curve + US macro from 1960 (GDM: USGG*, GDP CQOQ, NAPMPMI, USURTOT, CPI YOY, CPUPXCHG, CONSSENT, BICLB10Y, MOODCAAA/CBAA)

### Equities (GDM, 200wk, WSH, VPG, BEB)
20. **PIT index membership**: Russell 1000/3000 monthly to 1996 via INDX_MWEIGHT_HIST + END_DATE_OVERRIDE — **Bloomberg-proprietary mechanism; FTSE Russell licensing question on any other vendor**
21. Daily OHLCV + TOT_RETURN_INDEX_GROSS_DVDS for ~11,000 US names incl. delisted, 1996+
22. Fundamentals: standard ratios (ROE, ROIC, GROSS_MARGIN, D/E, CUR_RATIO) + raw items (NET_INCOME, CF_CASH_FROM_OPER, BS_TOT_ASSET, buybacks CF_PURCHSE_OF_COMMN_STOCK, IS_RD_EXPEND, BS_SH_OUT), annual fiscal-aligned 1999+; **PIT vintages** via FUND_PER/FUNDAMENTAL_PUBLIC_DATE overrides and BQL as-of (fa_act_est_data=a, fs=lr)
23. Consensus estimates: BEST_EPS/SALES/TARGET_PRICE/LTG pinned 1FY/2FY (BEST_FPERIOD_OVERRIDE), daily
24. Events: DVD_HIST_ALL, EQY_DVD_HIST_SPLITS, STOCK_BUYBACK_HISTORY
25. Classification/identifiers: GICS_*, ID_BB_GLOBAL (FIGI), CUSIP/CINS `/cusip/` resolution at 45k-ID scale, MARKET_STATUS (DLST)
26. Intl universe: IQLT PIT holdings (via BQL holdings-equivalent), prices/TR with currency=USD override

### Funds (13F)
27. BQL fundsuniv(['All','Primary']) — ~11,760 US hedge funds, monthly total_return 2000–2026, fund_incept_dt — **Bloomberg-proprietary fund db**
28. ETF/fund holdings via BQL holdings() (13F holdings themselves come from SEC EDGAR, NOT Bloomberg)

### Interactive Terminal dependency
29. **PORT** performance analytics, fed by daily PRTU.xlsx uploads from Schwab/IBKR (BloombergGPT/ArjunBloomberg.py). The ONLY interactive function used.
30. Intraday bars: bdib() recently added to bbg.py; no production consumer found. Not load-bearing.

## Hardest-to-replace (Bloomberg-proprietary or separately-licensed), ranked
1. PIT Russell membership (INDX_MWEIGHT_HIST) — GDM, VPG, BEB, 200wk backtests
2. ECFC daily consensus GDP/CPI by year — ASADO daily loop
3. BQL sovereign ratings 20Y history via issuerof() — ASADO fork loop
4. Eco release surveys (BN_SURVEY_MEDIAN) — Economic Surprise Lab
5. LF98OAS/LUACOAS (Bloomberg-owned indices) — Early Warning weekly
6. fundsuniv hedge-fund universe + returns — 13F
7. PIT fundamentals (FUNDAMENTAL_PUBLIC_DATE / BQL as-of) — GDM, LifeCycle
8. BEST_* estimates pinned to FY horizons — GDM
9. FX vol surfaces (RR/BF) 24 pairs — ASADO
10. Exchange foreign-flow relays — ASADO daily
11. FUND_FLOW / SHORT_INT ETF fields — ASADO daily
12. PORT (not data — the analytics function itself)
