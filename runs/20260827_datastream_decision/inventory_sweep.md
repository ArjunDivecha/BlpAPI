# Full Bloomberg consumer sweep (agent output, 2026-08-27)

## Active direct consumers beyond known list
- ASADO-exp-geopolitical-alpha — fork of ASADO, same 34-country collectors + collect_sov_ratings_bql.py (BQL ratings)
- Global Data Mart — equities OHLCV/fundamentals, ~60 futures + term structure, macro rates/inflation/vol/credit; reads master ledger in preflight
- WSH — 5,120-security daily price+covariate event-study panel
- Economic Surprise Lab — eco release-date event probes
- Visual Pattern Genre — Russell 3000 PIT OHLCV in tranches
- Pattern — NKY database via bbg_extended (import path looks broken/stale)
- Early Warning — short interest + weekly series
- LifeCycle — raw blpapi + bqlsvc BQL PIT cash-flow validation
- T2 Factor Timing Fuzzy (+Daily, in A Complete but actively edited) — country-ETF bid/ask tcosts, short rates, BDH fill validation
- NightWatch — infra connectivity probe only

## Dormant: INcome (income yields), Short-Interest-Signal, Research (raw blpapi util), VIX Trading, dow-theory-backtest (dual-source), SCHWAB API (2024, stale)

## Notes
- Market Top directory NO LONGER EXISTS on disk (only Investment Learnings verdict doc remains).
- Sweep covers direct API consumers only; downstream parquet readers not mapped.
