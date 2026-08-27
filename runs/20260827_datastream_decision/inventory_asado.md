# ASADO Bloomberg Data Inventory (agent output, 2026-08-27)

Universe: 34 T2 countries (scripts/collect_bloomberg.py:134-141). No BQL/bds anywhere in ASADO — all bbg.hist()/bbg.ref().

1. Govt bond yields 2/5/10/30Y — YLD_YTM_MID (Govt generics) / PX_LAST (Index generics); up to 34 countries; monthly master from 2000 + daily loop (10Y+2Y, 32/26 countries) from 2005.
2. Sovereign 5Y CDS (+1Y in daily loop) — PX_LAST; 20/34 countries; D14 names for FR/IT/PL/ES/ZA; monthly + daily.
3. 10Y inflation breakevens — PX_LAST; 8/34 DM countries; monthly.
4. Sovereign ratings (S&P/Moody's/Fitch, LC+FC) — RTG_* fields on GT***Y Govt generics; 32/34; monthly SNAPSHOT only (bbg.ref). Bloomberg-value-add: normalized cross-agency field taxonomy. HARD-ish to replicate.
5. Yield-curve slope — derived locally.
6. MIPD default probability — derived locally from CDS.
7. OIS/IRS 10Y swaps — PX_LAST on USSW10/EUSA10/ADSWAP10-style Curncy; 18/34; monthly. Z-spread derived.
8. "WIRP" — MISLABELED: actually just policy-rate levels (FDTR, EURR002W...), 24/34, monthly. Real WIRP probabilities NOT used. LOW migration risk despite label.
9. ECFC consensus GDP/CPI forecasts — ECGD{ISO2} {YY} Index year-specific + rolling; 34 countries (CPI missing DK/NL/SA/VN); monthly + DAILY loop (backfill 2008+, ~1200 hist calls). BLOOMBERG-PROPRIETARY (contributed economist survey). HARD.
10. "DDIS" — mislabeled: actually debt/GDP ratio indices (AUDEGDP...); 18/34; monthly. Low risk (IMF/WB data).
11. ETF passive/flow layer — 34 country ETFs; monthly: PX_LAST, EQY_SH_OUT, FUND_FLOW + creation-unit statics (2015+); daily loop: EQY_SH_OUT, FUND_NET_ASSET_VAL, FUND_TOTAL_ASSETS, SHORT_INT, SHORT_INT_RATIO (2010+). FUND_FLOW is BBG convenience; shares×NAV approach is source-agnostic.
12. PMI mfg+svc (S&P Global) — MPMI**MA/SA pattern; mfg ~30, svc ~13 countries; monthly from 2000. Licensed content — available via LSEG too (license question).
13. M2 YoY — candidate-list tickers; 34 countries; monthly from 2000. CB-published, low risk.
14. Foreign-flow daily indices — KR (KPCPNTFR/KQCPNTFR), TW (TAFINET/BUY/SELL), TH (THIVNET$), PH (VUPHBNET), ID (JASXFIBA/JASXFISA) + USDKRW/TWD/IDR FX; daily from 2005. Exchange-published, relayed by BBG; exchange sites geo-block direct access. MUST VERIFY on Datastream.

Also (from proven-tickers.md, ASADO-adjacent): industrial production YoY 34/34 monthly; CPI YoY actuals ~30; ECO release tickers with ACTUAL_RELEASE + BN_SURVEY_MEDIAN (survey history 2015+, 17-country GDP map); FX vol surfaces 24 pairs (V1W/V1M/V3M, 25R1M, 25B1M) daily 2006+; FX 3M forwards/NDFs; Citi Economic Surprise (CESIUSD/EUR/EM/G10/CNY) daily 2003+; commodity generics CL1/CO1/HG1/GC1/NG1; bond+equity index futures generics; credit indices CDX/iTraxx; VIX/VIX3M/MOVE/LF98OAS/LUACOAS; aggregate short interest (SIUSTOTL family); BQL historical sovereign ratings (rating(source=...) on CDS anchors, 33/34, 2015+).
