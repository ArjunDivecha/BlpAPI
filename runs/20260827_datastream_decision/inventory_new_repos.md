# New-repo inventory: GDM, WSH, VPG, LifeCycle, ESL, Early Warning, ASADO-geo (agent output, 2026-08-27)

## Global Data Mart (manual quota-guarded cohort pulls, not scheduled)
- Equities OHLCV: Russell-3000 PIT union, 11,011 names, 1996+, PX_OPEN/HIGH/LOW/LAST/VOLUME
- PIT membership: INDX_MWEIGHT_HIST + END_DATE_OVERRIDE on RAY Index, monthly 1996+
- PIT annual fundamentals: 51 fields × 3,137 securities, FUND_PER/FUNDAMENTAL_PUBLIC_DATE overrides
- Estimates: BEST_EPS/SALES/TARGET_PRICE/LTG_EPS pinned 1FY/2FY via BEST_FPERIOD_OVERRIDE, daily
- BDS events: DVD_HIST_ALL, EQY_DVD_HIST_SPLITS, STOCK_BUYBACK_HISTORY
- Futures: ~60 contracts all sectors, continuous + 12-deep curves, pinned custom-roll grammar
- Macro: 16 US series from 1960 (USGG curve, GDP CQOQ, NAPMPMI, USURTOT, CPI YOY, CPUPXCHG, VIX, MOVE, CONSSENT, BICLB10Y, MOODCAAA/CBAA)

## WSH — one-off event-study panel: 5,120 securities, daily TR/mktcap/px/volume 2017+, GICS snapshot (~20.5k hits)
## Visual Pattern Genre — one-off Russell 3000 PIT OHLCV backfill in tranches (RAY INDX_MWEIGHT_HIST)
## LifeCycle — one-off BQL PIT cash-flow validation (fa_act_est_data=a, fs=lr vs mr), 20-company cohort
## Economic Surprise Lab — recurring gated: ACTUAL_RELEASE + BN_SURVEY_MEDIAN + ECO_RELEASE_DT, 11 concepts × 20-30 countries, backfill 1990+
## Early Warning — WEEKLY recurring: LF98OAS/LUACOAS, VIX/VIX3M, NYSINYSE/SIUSTOTL/CIEQUSSI short interest, SPX breadth via INDX_MWEIGHT_HIST
## ASADO-exp-geopolitical-alpha — BQL sovereign ratings history: rating(source=SP|MOODY|FITCH, -20Y monthly) via issuerof(CDS anchor), 33/34 countries; in recurring loop dir

## Hardest proprietary mechanisms: BEST_FPERIOD_OVERRIDE consensus terms; BQL issuerof() ratings history; INDX_MWEIGHT_HIST PIT membership; FUNDAMENTAL_PUBLIC_DATE PIT fundamentals; ACTUAL_RELEASE/BN_SURVEY_MEDIAN eco surveys.
