# 13F / Market Top / BloomEconomicBook inventory (agent output, 2026-08-27)

## 13F (research layer active; BBG pulls idle since 2026-07-31)
- Fund HOLDINGS come from SEC EDGAR 13F filings, NOT Bloomberg. BQL holdings() NOT used.
- BQL fundsuniv(['All','Primary']) screening: ~11,760 US hedge funds, total_return by year 2000-2026, fund_incept_dt, mode=cached. BLOOMBERG-PROPRIETARY (fund db).
- CUSIP/CINS→ticker resolution via /cusip/ syntax, ref_batch: 45,265 CUSIPs, 35,214 mapped; fields ID_BB_GLOBAL, TICKER, GICS_*, SECURITY_TYP, COUNTRY_ISO, MARKET_STATUS.
- Prices: TOT_RETURN_INDEX_GROSS_DVDS monthly 2000+; 31,492 CUSIPs priced, 3.1M rows.

## Market Top — DEAD (killed 2026-06-04, dir deleted). Successor = Early Warning (ACTIVE, weekly runs):
- LF98OAS, LUACOAS (BBG-owned Bloomberg Barclays OAS indices — big migration risk), VIX/VIX3M, NYSINYSE, SIUSTOTL, CIEQUSSI, SPX breadth via bds INDX_MWEIGHT_HIST (current-members variant, survivorship-flagged in code).

## BloomEconomicBook — dormant since 2026-02
- One-time backfill: Russell 1000 PIT membership monthly 2000-2025 via INDX_MWEIGHT_HIST + END_DATE_OVERRIDE (961-1011 members/mo); FISCAL-periodicity fundamentals for 1,190 securities (TOT_COMMON_EQY, CF_PURCHSE_OF_COMMN_STOCK, CF_ISSUE_COM_STOCK, IS_RD_EXPEND, BS_SH_OUT) + PX_LAST, CUR_MKT_CAP, PX_TO_BOOK_RATIO.

## Proprietary flags: fundsuniv(), BQL+EXCEL unlock, INDX_MWEIGHT_HIST PIT membership, LF98OAS/LUACOAS, FIGI + GICS (Datastream uses ICB).
