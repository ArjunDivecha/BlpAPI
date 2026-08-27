# 200-week-quality + BloombergGPT + master ledger inventory (agent output, 2026-08-27)

## 200-week-quality (~$5M live)
- Production pipeline = v2 "Simplified 9-metric": RETURN_COM_EQY, RETURN_ON_INV_CAPITAL, GROSS_MARGIN, BETA_RAW_OVERRIDABLE, TOT_DEBT_TO_TOT_EQY, CUR_RATIO, NET_INCOME, CF_CASH_FROM_OPER, BS_TOT_ASSET + GICS_SECTOR_NAME, NAME, CUR_MKT_CAP + annual NET_INCOME/SALES_REV_TURN growth-vol history. Legacy v1 21-field list exists but is not live.
- Universe: RIY Index INDX_MEMBERS (~1007) → top 500 ex-financials; PIT membership via END_DT override in backtest. Intl: IQLT holdings PIT yearly 2015-2025 (~722 unique names), prices/TR in USD via currency override, fundamentals native ccy.
- Cadence: ANNUAL rebalance (monthly tested and rejected). Last live pull 2026-08-03; zero ledger requests since 2026-08-13.
- History: US prices 1997+, fundamentals 1999+; intl prices 2010+, fundamentals 2008+. Benchmark SPTR Index; intl IQLT/ACWX/ACWI.
- No FISCAL periodicityAdjustment anywhere in this repo (plain YEARLY).
- BBG-proprietary flags: Russell membership PIT mechanism, TOT_RETURN_INDEX_GROSS_DVDS, BBG-computed ratio fields (ROIC etc. — vendor formulas differ), BETA_RAW_OVERRIDABLE (intl already computes beta locally — template for migration).

## BloombergGPT
- NOT dormant: launchd keepalive service pings 10 tickers every 30s for connection health (iMessage/Telegram alerts). Largest request COUNT in ledger (25,062 requests since 08-13) but trivial hits (~2 each). Pure monitoring — irrelevant post-migration.
- ArjunBloomberg.py writes PRTU.xlsx portfolio upload INTO Bloomberg from Schwab/IBKR — feeds PORT. This is a PORT-dependency, not a data pull.

## Master ledger (logs/master_bloomberg_log.csv, 2026-08-13 → 08-27, post-fix)
| Caller | Requests | Est. hits |
| BloombergGPT (keepalive) | 25,062 | 50,124 |
| ASADO | 13,994 | 29,514 |
| Global Data Mart | 298 | 6,078 |
| OpusBloomberg self-test | 3 | 3 |
| NightWatch | 2 | 6 |
→ Real data consumption ≈ ASADO daily loops (~2,100 hits/day) + Global Data Mart + occasional project pulls. Well inside 500k/day; the binding constraint has been monthly unique securities + BQL compute, not daily hits.
- NEW callers discovered: Global Data Mart, NightWatch — must inventory.
