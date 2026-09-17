# Bloomberg Data Inventory — definitive, corrected

**Date:** 2026-09-10
**Purpose:** answer, definitively and with corrected numbers, *what data does this user actually get from Bloomberg, on which repos, and at what volume*, as the input to the Datastream/LSEG replacement decision.
**Method:** a static, read-only, zero-quota sweep of every repo under `A Working/` and `A Complete/` (7 cluster agents, 14 agents / 910 tool calls), followed by an adversarial verification pass — one verifier per cluster that re-opened every cited `file:line`, re-counted every stated number, and filed `refuted` / `missed` lists. No Bloomberg session was opened and no script was run at any point. All volumes come from the already-written master ledger at `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/master_bloomberg_log.csv` and the per-repo quota logs.
**Outputs:** this report, plus the machine-readable table at [/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.parquet](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.parquet) (canonical) and its xlsx twin ([/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.xlsx](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.xlsx)).

## Confidence

**High** on structure, repo attribution and field mnemonics: the verifiers found no fabricated field name, path or call site anywhere in the surviving inventory, and every load-bearing number that was not explicitly refuted reproduces from disk.

**Medium** on request volumes. Every figure below is derived from the master ledger over the window stated, and the raw inventory's volume *framing* was itself refuted once (see Corrections): ledger totals over unequal windows are not comparable, so only **daily rates** are quoted here where a rate is available.

**Low / unknown** in three specific places, flagged inline: the field set of the T2 Mega Factor workbook (workbook absent from disk), the full 34-country ticker tables of the ASADO monthly collectors (only universe sizes and representative tickers were enumerated), and whether the Master Database Excel workbooks are still being refreshed by hand (mtime 2026-08-31 suggests recent use but no refresh log exists).

**Corrections applied:** 57 refuted claims and 33 missed items across the 7 clusters. 71 of the 159 rows in the parquet carry a `correction_note`. Where a verifier refuted a number the corrected value is in the row and the refuting evidence is in the note. Where the verification itself was uncertain, that is said so.

---

## Consumers

41 repos carry a Bloomberg dependency. "Direct" = opens a session or drives the Excel Add-in; "indirect" = reads a Bloomberg-derived artifact; "infra" = wraps/probes without pulling.

| Repo | Status | Cadence | What it pulls | Approx. universe |
|---|---|---|---|---|
| Global Data Mart | active | manual cohorts, no scheduler | The ingest layer: research-vintage prices/fundamentals/announcements/security master, R3000 PIT panels, futures, US macro | 6,784-name vintage; 11,011 R3000 union; 63 futures roots |
| ASADO | active | daily 07:30 + loop 11:30 + monthly manual | Country-master T2 workbook, sovereign yields/CDS, ratings, ECFC consensus, FX vol, ETF flows, eco surprises, FX/commodities | 34 countries; 1,047 daily / 1,109 monthly T2 series |
| BloombergGPT | active | 30-second keepalive loop (launchd KeepAlive) | Keepalive rotation; dormant ETF country-flow decomposition; PORT/BBU; HTTP data broker | 10 keepalive tickers; 121 ETFs; 8 portfolios |
| Visual Pattern Genre | active | monthly cron (1st, 07:00) | PIT Russell 3000 membership + survivorship-free OHLCV; futures/curve probe | 11,011 union / 7,847 net-new |
| Early Warning | active (degraded) | weekly Mon 08:00, launchd | HY/IG OAS (Bloomberg-owned indices), NYSE & total short interest, VIX term structure | 7 index series |
| 200-week-quality | active | manual annual rebalance + ad-hoc backtests | PIT R1000 membership, fundamentals, weekly prices, index TR series, GMO fund benchmark | ~766–1,006 tickers; ~500 live names |
| Master Database (Excel workbooks) | active | manual Terminal refresh | The shared T2 Excel pull surface: BDH price/valuation/macro panels + BDP links | 34 countries, 290 securities (daily), 352 (monthly) |
| T2 Factor Timing Fuzzy | active | manual pipeline | Indirect — reads Country Bloomberg Data Master T.xlsx | 34 countries |
| T2 Factor Timing Fuzzy Daily | active | manual pipeline | Indirect — reads the Daily workbook + a 1-ticker BDH fill probe | 34 countries |
| 13F | dormant | ad hoc, last pull 2026-05-28 | Hedge-fund universe & returns, CUSIP resolution, monthly TRI price spine, event-study daily returns | 11,760 funds; 30,473 CUSIPs; 20,732 priced |
| WSH | dormant | one-off, 2026-07-27 backfill | PIT R3000 universe, identifiers, price/covariate panel, BQL company_events, SPX control set | 5,120 securities; 503 SPX names |
| LifeCycle | dormant | one-off, 2026-08-06 | PIT cash-flow history LR vs MR filing vintages (BQL as-of) | 20-company cohort × 2 filing statuses |
| Economic Surprise Lab | dormant | manual, last pull 2026-07-13 | Eco release actuals vs survey medians; 34-instrument return panel; R2 calendar discovery | 95 eco tickers; 34 instruments |
| BloomEconomicBook | dormant | manual, last output 2026-02-05 | R1000 PIT membership, monthly market panel, fiscal fundamentals, field discovery | ~1,000 names/month; 243 months |
| Short-Interest-Signal | dormant | one-off, 2026-07-15 | Aggregate US short-interest series + SPX | 6 series |
| INcome | dormant | one-off, as-of 2026-06-12 | Treasury/TIPS/breakeven/BVAL-muni yields + dividend ETF snapshot | ~21 tickers |
| T2 Factor Timing Fuzzy Long Short | dormant | manual | Indirect — Country Bloomberg Data Master T.xlsx | 34 countries |
| T2 Factor Timing Fuzzy Value | dormant | manual | Indirect — Country Bloomberg Data Master T.xlsx | 34 countries |
| T2 Econ | dormant | manual | Indirect (ASADO duckdb) **and direct** — Step One reads the Master Database workbook | 34 countries; 9 flow variables |
| T2 GDELT | dormant | manual | Indirect only — return labels in Normalized_T2_MasterCSV.csv | 34 countries |
| GDELT Factor Timing Fuzzy Daily | dormant | manual | Indirect only — return labels | 34 countries |
| Factor-Timing-Value (Repo2Dataset) | dormant | manual | Indirect — Country Bloomberg Data Master T.xlsx | 34 countries |
| Country-Factor-Momentum-Strategy (Repo2Dataset) | dormant | manual | Indirect — Country Bloomberg Data Master T.xlsx (two byte-identical copies) | 34 countries |
| T2-Mega-Factor-Timing-V2 (Repo2Dataset) | dormant | manual | Indirect — reads sheet 'Data from bloomberg' of an **absent** workbook | unknown |
| Pattern | dormant | backfill only | PIT R1000 + Nikkei 225 membership and OHLCV, GICS/BICS classifications | ~1,300 R1000; ~225 NKY; ~3,000 classified |
| Production | dormant | manual Excel | Excel Add-in BDH/BQL/BDP workbooks + archived Schwab IRA BDP lineage | 34 country indices/ETFs; 25 archived Schwab workbooks |
| direnv/dow-theory-backtest | dormant | manual | Extended-history index levels + USGG3M risk-free | 7 indices |
| ASADO-exp-geopolitical-alpha | dormant | never run | Code copy of the ASADO collectors — no own pulls | n/a |
| ASADO-exp-geopolitical-alpha-now | dormant | never run | Indirect — reads (or fails to read) the T2 workbook; no session opened | 34 countries |
| Research | dormant | manual, 2024-era | 34-ETF total-return panel; NYA+CCMP ROE screen | 34 ETFs; composite-index members |
| NightWatch | infra | continuous + weekly preflight | VM/port health probe (TCP only) + ad-hoc `BBG <ticker>` chat quote | 1 endpoint; 1 ticker/query |
| OpusBloomberg | infra | imported by everything | The shared `bbg.py` wrapper; field-metadata harvest; discovery probe | whole seat field universe |
| News (archive) | dead | archived 2026-06-19 | Daily prices/returns for the news asset DB (archived blpapi fetchers) | 970 tickers + 15 factors |
| News (Repo2Dataset copy) | dead | snapshot ~2026-02-17 | Superseded copy of the same 970-ticker pipeline | 970 tickers + 15 factors |
| BloomEconomicBook (Repo2Dataset copy) | dead | last ran 2026-02-05 | Dead archive copy; **do not count as a second consumer** | ~970 names/month |
| IBKR MCP | dead | one-off | Orphan manual Terminal export of VIX history — no consumer | 1 series |
| SCHWAB API | dead | 2024 notebook | Raw blpapi per-position market data | Schwab positions |
| VIX Trading | dead | last output 2025-04-20 | 20-instrument multi-asset price menu | 20 instruments |
| QScreen Original | dormant | not implemented | Hand-built opportunity spreadsheet (mnemonics present, no generating script) + a *proposed* pull | unknown |
| AA | non-pulling | manual | Writes Bloomberg BBU/PORT **upload format** — pulls nothing | 7 positions |
| Muse/blp_free | replacement | manual | The Bloomberg-free FRED/World Bank/BIS/Yahoo replication of the 41-sheet country master — prior art for the migration | 34 countries |

**Deliberately excluded as non-consumers** (verified zero Bloomberg call sites or zero data dependency): Muse, Bloomberg Leak Audit, Tracker (all four of its launchd jobs are IBKR/WSH-only), QScreen (QuantConnect-native data).

**Duplicate-surface warning.** The ASADO repo exists as **four** worktrees carrying the full collector set (main, exp/geopolitical-alpha, exp/geopolitical-alpha-now, plus a macrostate-stage12 checkout). A naive migration-target count over-counts ASADO 4x, and there is a real double-pull risk if more than one worktree runs the loop. Likewise `A Complete/Repo2Dataset/Repo2Dataset/*` mirrors `A Working/BloomEconomicBook` and `A Working/News` — the News files are byte-identical, the BloomEconomicBook files are **not** (all three `.py` files differ), so it is a snapshot, not a strict copy.

---

## Data items by category

Field mnemonics are quoted exactly as they appear in code or in the workbook formula arguments.

### Equities prices & total returns
`PX_OPEN, PX_HIGH, PX_LOW, PX_LAST, PX_VOLUME, TOT_RETURN_INDEX_GROSS_DVDS, DAY_TO_DAY_TOT_RETURN_GROSS_DVDS, CHG_PCT_1D/1W/1M/YTD, EQY_SH_OUT, CUR_MKT_CAP`
Universe: 6,784-name frozen vintage (GDM) · 11,011-name R3000 PIT union (GDM/VPG) · 5,120 (WSH) · ~1,000/month (BloomEconomicBook, 13F) · 970 (News) · 766–1,006 (200-week-quality) · 34 country indices/ETFs. Frequency: daily, weekly and monthly variants. History: GDM research vintage 1968-01-02 → 2026-06-30 (29,604,653 rows); R3000 panels from 1996-01-01; 13F monthly TRI from 2000; WSH panel from 2017; VIX Trading 1995-01-03 → 2024-12-31.
Consumers: GDM, ASADO (overnight bars), Visual Pattern Genre, 200-week-quality, 13F, WSH, BloomEconomicBook, Research, VIX Trading, Pattern, News, IBKR MCP (artifact).
Volume: the single largest *field* surface. GDM alone logged 11,298 HistoricalDataRequests in 2026-08-14 → 2026-09-09 — 94.7% of its ledger rows. 13F's full TRI build wrote 1,781,988 rows across 20,732 securities; its evo-v1 expansion added 636,845 rows across 13,163 securities.

### PIT fundamentals
`SALES_REV_TURN, GROSS_PROFIT, EBIT, EBITDA, NET_INCOME, IS_RD_EXPEND, IS_INT_EXPENSE, IS_EPS, BS_TOT_ASSET, BS_TOT_LIAB2, TOTAL_EQUITY, TOT_COMMON_EQY, CASH_AND_MARKETABLE_SECURITIES, BS_SH_OUT, WORKING_CAPITAL, BS_ST/LT_BORROW, CF_* (12 lines), RETURN_COM_EQY, RETURN_ON_INV_CAPITAL, RETURN_ON_ASSET, GROSS/OPER/PROF_MARGIN, CUR/QUICK_RATIO, TOT_DEBT_TO_*, BOOK_VAL_PER_SH, IS_DIV_PER_SHR, BS_GOODWILL, BS_DISCLOSED_INTANGIBLES, BS_INVENTORIES, BS_PFD_EQY, BS_ACCT_NOTE_RCV, BS_ACCT_PAYABLE, BS_GROSS_FIX_ASSET, IS_SGA_EXPENSE, IS_OPERATING_EXPN, IS_INC_TAX_EXP, PRETAX_INC, IS_AVG_NUM_SH_FOR_EPS, ARD_*/ARDR_* as-reported lines, TRAIL_12M_EPS, EQY_DVD_YLD_12M, CF_FREE_CASH_FLOW, CF_PURCHSE_OF_COMMN_STOCK, CF_PURCHSE_OF_TREASRY_STOCK, CF_ISSUE_COM_STOCK, VOLATILITY_260D, BETA_RAW_OVERRIDABLE`
Universe: 6,784 securities × 4 PIT slices (GDM annual_lr / annual_mr / quarterly_lr / quarterly_mr) · ~500 live names (200-week-quality) · ~1,000/month (BloomEconomicBook) · 20 companies (LifeCycle as-of validation). Frequency: annual and quarterly, PIT-pinned via `fpt`, `fpo=range(-100,0)`/`range(-400,0)`, `fa_act_est_data=a`, `fs=lr|mr`, `as_of_date`, `FUNDAMENTAL_PUBLIC_DATE`, `FILING_STATUS`. History: 1980-01-31 → 2026-05-31 (69,066,580 rows across the four GDM slices); 1999–2026 (200-week-quality).
Consumers: GDM, 200-week-quality, BloomEconomicBook, LifeCycle.
Volume: 69.1M rows held; ~27.3M of them in the quarterly_mr slice alone.

### Estimates & analyst consensus
`BEST_EPS, BEST_SALES, BEST_TARGET_PRICE, BEST_PE_RATIO, BEST_EPS_NEXT_YR, BEST_LTG_EPS, BEST_DPS, BEST_ROE, BEST_DIV_YLD, BEST_PX_BPS_RATIO, BEST_PX_CPS_RATIO, BEST_PX_SALES_RATIO, BEST_CUR_EV_TO_EBITDA, BEST_EPS_3MO/1MO_PCT_CHG, BEST_SALES_3MO_PCT_CHG, BEST_TARGET_PRICE_PCT_CHG_1M/3M, EARN_REV_UP/DN_NUM_BROKERS_3M, BEST_EPS_STDEV, BEST_EPS_NUMEST, EQY_REC_CONS, TOT_BUY/HOLD/SELL_REC, EARN_SURPRISE_PCT, PE_RATIO, PX_TO_BOOK_RATIO, EV_TO_T12M_EBITDA, ENTERPRISE_VALUE, DVD_YILD, DVD_PAYOUT_RATIO, INDX_ADJ_POS_PX_EE`
Universe: 3,137-name vintage universe for the 35-mnemonic `free_fields` block (92 parquet outputs on disk) · 6,784 for `estimate_terms` (BEST_* pinned at 1FY/2FY via `BEST_FPERIOD_OVERRIDE`) · 34 MSCI country indices (index-level valuation factors). Frequency: monthly (free_fields) and daily (estimate_terms). History: 1996-01 → 2026-07 market data; BEST_* start 2002 (target price) to 2008 (DPS); estimate_terms bounded at 2015-01-01.
Consumers: GDM, ASADO T2 workbook, Master Database workbook, Production, Pattern.
Volume: medium (one request per security-field-month). The 92 output parquets are the largest single expansion of GDM's equity surface since 2026-08-27.

### Index membership & index levels
`INDX_MWEIGHT_HIST` (with `END_DATE_OVERRIDE` per date; `INDX_MEMBERS` rejected for date overrides), `INDX_MEMBERS` (with `END_DT`), BQL `members('RAY Index', dates=…)`, `members('SPX Index')`, plus country index level series (`MX*`, `MSDU*`, `MSEU*`, `WCAU*`, `SPX`, `CCMP`, `RTY`, `SHCOMP`, `TAMSCI`, `NKY`, `RAY`, `RIY`) on `PX_LAST` / `tot_return_index_gross_dvds` / `IX109` / `IN090`.
Universe: RAY Index (Russell 3000) and RIY Index (Russell 1000) — 366 monthly dates 1996-01 → 2026-06, union 11,011 tickers, ~2,730–3,079 members per date; NKY 225; SPX 503; 34 country indices; 31 WCAU market-cap indices. Frequency: monthly PIT, annual reconstitution snapshots, daily levels. History: 1996-01 → present (Pattern back to 1996 with pre-2005 backfill).
Consumers: GDM, Visual Pattern Genre, Pattern, WSH, 200-week-quality, BloomEconomicBook, Research, Early Warning (retired breadth), Master Database workbook.
Volume: the membership pulls are cheap (one BDS call per date); the *derived* price pulls over the union are what cost — VPG's R3000 panel targets 7,847 net-new tickers × 6 OHLCV fields.
**Note:** the registered GDM dataset `equities.membership_pit` names `sources/equities/ingest/pull_membership.py` as its refresh script — that file **does not exist** in GDM. The 11,011-name union was actually produced out of Visual Pattern Genre (the registry's `pre_migration_path`).

### Macro & rates
`USGG3M, USGG2YR, USGG5YR, USGG10YR, USGG30YR, YLD_YTM_MID` (GT***Y Govt generics), swap rates `ADSWAP10/BCSW10/CDSW10/DKSW10/EUSA10/IRSW10/JYSW10/KWSW10/MPSW10/USSW10/PZSW10/SASW10/SKSW10/SFSW10/THSW10/TYSW10/BPSW10 Curncy`, policy rates `FDTR, EURR002W, UKBRBASE, RBATCTR, BZSTSETA, CABROVER, CHOVCHOV, CHLR12M, INRPYLDP, IDBIRATE, KORP7DR, MAOPRATE, MXONBR, PPCBKRPO, PORTEFCT, SARPRT, SWRRATEI, SZLTTR, TABIRATE, BTRR1DAY, TRINT1W`, `GDP CQOQ, NAPMPMI, USURTOT, CPI YOY, CPUPXCHG, CONSSENT, BICLB10Y, MOODCAAA, MOODCBAA`, REER `BISB*R`, GDP `EHGD*Y`, current account `EHCA*`, debt/GDP `HPDD*` / `[CC]DEGDP Index`, `M2` `[CC]…`, PMI `MPMI[CC]MA/SA`, industrial production.
Universe: 34 T2 countries (ASADO); 16 US tickers (GDM `macro.series_daily`); 22 unique CB rate tickers; 17 swap tickers; 34 REER; 34 debt/GDP; 31 PMI manufacturing / 16 services; 30 CPI. Frequency: daily (rates, VIX, MOVE), monthly (CPI, PMI, unemployment, M2, sentiment), quarterly (GDP). History: 1960-01-04 → present (GDM); 2000-01-01 → present (ASADO monthly); 1999-12-31 → present (Excel workbook).
Consumers: GDM, ASADO, Master Database workbook, T2 workbook, INcome, Economic Surprise Lab.
Volume: ~150 series, low per-series cost; GDM's macro module is explicitly **on-demand only** in the registry (`futures.continuous :127`, `tbill :150`).

### Sovereign CDS & credit
`PX_LAST` on `[ISSUER] CDS USD SR 5Y Corp` (20 countries, 5 with D14 contracts) and 1Y CDS (18 series).
Universe: 20 issuers. Frequency: monthly (full history 2000-01-01 → present) and daily (nightly 15-day window). Consumers: ASADO (both branches).
Volume: ~38 series.

### Credit OAS & spreads
`LF98OAS Index` (US high-yield OAS) and `LUACOAS Index` (US investment-grade OAS) → `PX_LAST`.
Universe: 2 securities. Frequency: daily series appended weekly with a 5-day overlap tail. History: 1994 → present. Consumer: Early Warning. **These are Bloomberg-owned indices with no third-party equivalent — the hardest single replacement in the active-signal cluster, and they feed a live weekly signal.** The same two tickers are also pulled inside ASADO's market-implied collector.

### FX & vol surfaces
`{FXPAIR}{V1W|V1M|V3M|25R1M|25B1M} Curncy` (24 pairs × 5 points = 120 IV series), `{ROOT}3M Curncy` 3M forwards (25, incl. 8 NDF roots `BCN/CHN/IRN/IHN/KWN/MRN/PPN/NTN`), risk indices `VIX Index, VIX3M Index, MOVE Index, DXY Curncy, BBDXY Index`, 10Y breakevens (`USGGBE10`, 9 dict entries / 6 distinct tickers), FX spot (26 Curncy) and `VOLATILITY_360D` (26).
Universe: 120 IV series + 25 forwards + 7 risk indices + 6 breakevens + 26 spot + 26 vol. Frequency: daily. History: 2006-01-01 → present (ASADO); VIX3M from 2002 (the Bloomberg cache is the only VIX3M 2002–2009 source Early Warning has); breakevens from 2000.
Consumers: ASADO, Early Warning, Master Database workbook, INcome.

### Futures & commodities
`PX_OPEN, PX_HIGH, PX_LOW, PX_LAST, PX_VOLUME` on generics, pinned-roll grammar `<root> <N> R:03_0_N_<adj> Comdty` (roll 3 days before expiry, no price adjustment), `FUT_CUR_GEN_TICKER` for the roll calendar; `XAU Curncy, CO1/CO2 Comdty, HG1/2, GC1/2, NG1/2, SPGCAG Index`.
Universe: **63 roots** for the term-structure/continuous pull (energy, metals, ags, rates, equity-index, FX); **47 roots** for the roll calendar, which is built from `futures_curves.parquet`; up to 12 generic slots per root. Frequency: daily. History: 1990-01-02 → present.
Consumers: GDM, Visual Pattern Genre (probe), Master Database workbook, Economic Surprise Lab (return panel), ASADO (commodity curves).
Volume: 63 roots × up to 12 slots × 5 fields is the largest single-request-footprint item in the futures surface, but it is on-demand only.

### Economic releases & surprises
`ACTUAL_RELEASE` (first print), `BN_SURVEY_MEDIAN` (consensus), `ECO_RELEASE_DT`; `PX_LAST` on ECFC consensus tickers `ECGD{CC}` / `EHGD{CC}Y` / CPI.
Universe: 10 concepts × 31 countries (95 eco tickers: CPI 31, unemployment 27, GDP 17, PMI 20) with 41,349 frozen events 1996-11-01 → 2026-07-10; ECFC 34 countries from 2010-01-01 (loop variant: 31 economies, target years from 2008). Frequency: event-driven with a daily 185-day nightly window. Consumers: Economic Surprise Lab (the **puller**), ASADO loop, GDM (custodian only).
Volume: ~206 history requests per ASADO loop run; ECFC backfill ~1,200 hist calls (~7 min), nightly incremental ~120.
**Attribution:** `macro.release_events` and `macro.surprises_pit` are registered in GDM with `refresh: None`. GDM is a custodian, not the puller.

### Ratings
`RATING_FIELDS` (6 `RTG_*` mnemonics, S&P / Moody's / Fitch, LT LC+FC) via ref_batch; BQL `rating(source=SP|MOODY|FITCH)` via `rating()` on `issuerof()` anchors (21-point scale).
Universe: 32/34 countries on GT[CCY]10Y Govt generics (snapshot); 33 BQL anchors (history). Frequency: monthly snapshot and monthly full-replace history. History: Bloomberg serves BQL rating history from ~2015 (Moody's from ~2017-02) against a 20-year request. Consumer: ASADO.
Volume: 99 BQL queries per monthly replace (33 anchors × 3 sources, dedup-free loop).

### Funds, ownership & flows
BQL `fundsuniv(['All'|'Primary'|'Active'])` filtered `fund_typ=='Hedge Fund'` and `cntry_of_domicile=='US'`, `name(), fund_typ, cntry_of_domicile, fund_incept_dt`, `#trailing_5y_return_<year> = total_return(calc_interval=range(...))`, `TOT_RETURN_INDEX_GROSS_DVDS` on fund IDs, BQL `holdings()` for concentration, `GQETX US Equity` (GMO proprietary fund), exchange foreign-flow indices (`KPCPNTFR`, `KQCPNTFR`, `TAFINET/BUY/SELL`, `THIVNET$`, `VUPHBNET`, `JASXFIBA/FISA`).
Universe: ~11,760 nominal hedge funds (464 active primary for the live screen); 313 fund IDs with monthly return history; 34 country ETFs for the concentration panel; 5 Asian markets / 12 flow tickers; 1 GMO fund. Frequency: annual rankings (27 snapshots 1999–2026), monthly return history, quarterly concentration snapshots, daily flows. History: fund inception → 2026; concentration 2016-06-30 → present; flows 2005.
Consumers: 13F, ASADO, 200-week-quality, Production.
Volume: 13F's fund ranking query is the single most expensive BQL call measured — `HITS_PER_QUERY = 11,760 × 5 = 58,800`.

### ETF layer
`EQY_SH_OUT, FUND_NET_ASSET_VAL, FUND_TOTAL_ASSETS, FUND_FLOW, SHORT_INT, SHORT_INT_RATIO`, BDS `FUND_HOLDINGS` (override `REFERENCE_DATE`), ref_batch `COUNTRY_OF_RISK, COUNTRY_OF_INCORPORATION, EXCH_CODE`, creation-unit statics `ETF_STATIC_FIELD_MAP`, `AVERAGE_BID_ASK_SPREAD_%, BID, ASK`.
Universe: 34 US-listed country ETFs (ASADO + T2 experiments); 121-ETF master list (BloombergGPT, top-5-tier classification). Frequency: daily shares/NAV/AUM, monthly holdings snapshots, monthly statics. History: ~2003 (EEM launch) → present; ASADO ETF statics from 2015-01-01.
Consumers: ASADO (monthly + loop), BloombergGPT (dormant since 2026-04-30), T2 Factor Timing Fuzzy (one-off tcost experiment), Production.

### Corporate actions & events
`DVD_HIST_ALL` (dividends), `EQY_DVD_HIST_SPLITS` (splits), `STOCK_BUYBACK_HISTORY` (announced buybacks), `EARN_ANN_DT_TIME_HIST_WITH_EPS` (BDS bulk; `ANNOUNCE_DT` on the refdata route), BQL `get(company_events(dates=range(...)))` returning `DATE, TYPE, ANNOUNCED_DATETIME, DESCRIPTION, ATTENDEES`.
Universe: 6,784 securities (GDM announcements, 6,706 ok / 78 no_data); full SPX 503 for the WSH ground truth; per-ticker for events. Frequency: event history. History: full available, frozen ≤ 2026-06-30 (GDM, 396,800 rows); WSH default window 2014-2016.
Consumers: GDM, WSH. **`company_events` is Bloomberg-proprietary — DAPI exposes none of it.**

### Security master & reference
`NAME, ID_BB_GLOBAL, ID_BB_SECURITY, ID_BB_UNIQUE, TICKER, EXCH_CODE, ID_EXCH_SYMBOL, SECURITY_TYP, SECURITY_TYP2, MARKET_STATUS, GICS_SECTOR/INDUSTRY_GROUP/INDUSTRY/SUB_INDUSTRY_NAME, BICS_LEVEL_1..3, COUNTRY_ISO, CRNCY, LONG_COMP_NAME, NUM_OF_EMPLOYEES, EQY_SH_OUT_REAL, EQY_INIT_PO_DT, EQY_PRIM_EXCH_SHRT, INDUSTRY_SECTOR, ID_ISIN, SEDOL1, /cusip/<CUSIP>, /isin/<ISIN>`.
Universe: 6,784 (research vintage, 6,780 ok / 4 no_data); 3,137 (ref_fields vintage, 17 mnemonics, `EQY_DELISTING_DATE` excluded — returns `BAD_FLD`); 30,473 CUSIPs (13F, 22,945 mapped); 5,120 (WSH identifier resolution). Frequency: snapshot. History: current + vintage snapshots.
Consumers: GDM, 13F, WSH, Pattern, 200-week-quality, Production, Research.

### Short interest
`SIUSTOTL, SDUSTOTL, SFUSTOTL, NYSINYSE, NYSIPRTS` (index level, `PX_LAST`); `SHORT_INT`, `SHORT_INT_RATIO`, `CIEIQUSSI` (Citi positioning proxy).
Universe: 6 US aggregate series + 34 ETFs with per-ETF short interest. Frequency: semi-monthly (NYSE dissemination lag ~2 weeks; the ETF short interest lands only on FINRA settlement dates) with daily series appended as available. History: NYSINYSE/NYSIPRTS from 1991; SIU*/SDU*/SFU* from 2008 (`SIUSTOTL` stopped updating 2026-06-15 and is retained as last-available evidence); CIEQUSSI from 2013.
Consumers: Early Warning, Short-Interest-Signal, ASADO.

### Portfolio analytics (Terminal functions)
No market data is pulled. `PORT`/`PRTU` portfolio blocks written to `PRTU.xlsx`; BBU upload schemas (`ToBloom`, `BloomIndexWt`, `Ticker/Portfolio/Shares/Cost Date`; AA writes `ID, PID, QUANTITY, DATE, SKIP`).
Universe: 8 portfolios (COUNTRYMOM, COUNTRYVAL, IRAMOM, MUNI, SCHWAB, …); 7 AA positions. Consumers: BloombergGPT, Production, AA.
**`PORT` is NOT the only interactive function in use** — the Excel Add-in workbook surface below is a first-order Terminal dependency the prior inventory missed entirely.

### Excel Add-in workbooks (Terminal surface)
Live `=BDH()` / `=BDP()` / `=@BQL()` formulas evaluated by the Terminal when the workbook is opened.
Files: `/Users/arjundivecha/Dropbox/AAA Backup/Master Database/Country Bloomberg Data Master T.xlsx` (41 sheets, 38 BDH, 1,292 BDH + 204 BDP cells) · `… T Daily.xlsx` (39 sheets, 36 BDH, 1,224 BDH + 204 BDP) · `… T Weekly.xlsx` (Days=A, Per=W, Fill=P) · `… T Frozen Daily.xlsx` (formulas stripped, 0 BDH/BDP) · `Country Index Total Returns to 1959.xlsx` (34 BDH formulas, history from 1959-12-31).
Fields: `PX_LAST, MOV_AVG_120D, RSI_14D, tot_return_index_gross_dvds, volatility_360D, volatility_20D, EARN_YLD, PE_RATIO, BEST_PE_RATIO, INDX_ADJ_POS_PX_EE, BEST_ROE, BEST_PX_CPS/BPS/SALES_RATIO, BEST_DIV_YLD, BEST_EPS, TRAIL_12M_EPS, LONG_TERM_PRICE_EARNINGS_RATIO, OPER_MARGIN, TOTAL_DEBT_TO_CURRENT_EV, BEST_CUR_EV_TO_EBITDA, IN090, IX109`; macro sheets `BISB*R, EHGD*Y, RSSC*OR, EHCA*, WCAU*, HPDD*`, plus `FX=USD, Dir=V, CDR=5D/7D, Fill=P, Dts=H/S` overrides.
Universe: 34 country rows × 38 sheets, 1,292 (ticker, field) cells; **290 distinct securities** in the Daily workbook (352 monthly), 34 columns per sheet. Frequency: daily / weekly / monthly variants. History: 1999-12-31 → present (1959 for the total-returns file). Refresh: manual, Terminal-linked; T Daily and T last refreshed 2026-08-31, T Weekly 2025-12-17, Frozen Daily 2026-02-24.
Readers: T2 Factor Timing Fuzzy, T2 Factor Timing Fuzzy Daily, T2 Factor Timing Fuzzy Value, T2 Factor Timing Fuzzy Long Short, T2 Econ (direct, via Step One), GDELT Factor Timing Fuzzy Daily, Factor-Timing-Value, Country-Factor-Momentum-Strategy, MacroState_2026_09_06 (via ASADO), plus Production and the archived Schwab IRA lineage. Also a separate ASADO-owned surface, `T2 Bloomberg Master.xlsx` + `scripts/config/t2_bbg_manifest.json`.
**This is a ~1,200-series-per-country surface that must be replaced as a unit, and it is exactly what `Muse/blp_free` (2026-08-05) and `direnv/bloomberg_free_replacements.md` (2026-05-27) were already built to replace.**

### Field metadata & discovery (no data quota)
`//blp/apiflds` `CategorizedFieldSearchRequest` / `FieldListRequest` / `FieldInfoRequest` across 88 search terms; `//blp/instruments` `curveListRequest` / `govtListRequest` / `instrumentListRequest` / SECF search; `/blp/refdata`, `/blp/historical`, `/blp/bulkdata` allow-listed broker endpoints; BEQS screens.
Universe: the whole seat field universe (57,126 mnemonics harvested 2026-06-12) and a 34-country curve enumeration. Consumers: OpusBloomberg, BloombergGPT, BloomEconomicBook, Economic Surprise Lab, NightWatch (health probe), Early Warning (connection probe), 13F (fund metadata).
Volume: zero data-quota — metadata endpoints do not bill against the unique-security cap.

---

## Corrections applied

The raw inventory had real numeric errors. These are the material ones; every one is carried into the parquet's `correction_note`. 57 claims were refuted in total.

**Fabrications removed**
1. `EICU/EIBA/EICR` were attributed to ASADO's `t2_bbg_manifest.json` — grep returns **0 occurrences**. Those tickers exist only in the Master Database workbook's sharedStrings (`EICUAUST Index`, `EIBAAUST Index`, `EICRAUST Index`). The claim conflated two sources.
2. `convert_to_bloomberg_rows()` in AA's export script **does not exist**. The real function is `build_holdings_dataframe()` at `aa_bloomberg_export.py:95`.
3. Early Warning's NYSINYSE evidence cited `fetch_bloomberg_shortint.py:73` — the file is 64 lines long. The pull is the first `PULLS` tuple at `:43`.

**Numbers corrected**
4. **Futures roll calendar is 47 roots, not 63.** The 63-root `FUTURES_UNIVERSE` belongs to `pull_futures.py`; `roll_calendar.parquet` is built from `futures_curves.parquet` (47), and `registry.py:132` itself flags `futures.continuous` as "63 roots — a superset of futures.curves".
5. **The Daily T2 workbook holds 290 distinct securities, not 186** (>50% undercount), across 39 sheets / 36 BDH — not "36 of 40" (the monthly workbook has 41 sheets / 38 BDH; "40" conflated the two). The monthly workbook footprint is 352.
6. **Fundamental catalog v4 is 85 fields against v1's 39 — a 46-field delta, of which the ARD_/ARDR_ family is 28.** The raw "24 added in v4" is unreconcilable with the only artifacts on disk.
7. **ASADO T2 series counts were column counts.** Deduped unique series: 1,047 daily (1,022 USD + 25 local) and 1,109 monthly — not 1,224 / 1,292, a ~17% overstatement material to the quota argument. The script's own docstring carries the wrong figure.
8. **ASADO universe counts:** 10Y Bond sheet 25 tickers (not ~18); debt/GDP 34/34 (not 18/34); PMI services 16 (not 13); central-bank rate tickers 22 unique (not 24, and the Philippines ticker is `PPCBKRPO`); foreign flows 12 (not 14); breakevens 9 dict entries / 6 distinct (not 8); sovereign-rating BQL 33 anchors × 3 = 99 (not 32 × 3 = 96).
9. **ETF holdings override is `REFERENCE_DATE`, not `FUND_HOLDINGS_AS_OF_DT`** — the latter is defined at `etf_flow_decomposition.py:79` and never referenced again.
10. **200-week-quality's conservative formula pulls `EQY_SH_OUT`, not `BS_SH_OUT`** — the latter appears nowhere in the repo.
11. **`pull_short_rates_bbg.py` pulls DAILY**, not monthly; the "monthly" label came from a stale docstring. Monthly was deliberately rejected because it drops non-print months.
12. **VIX Trading has 20 instruments, not 21, and only 4 resolve to `TOT_RETURN_INDEX_GROSS_DVDS`**, not 19.
13. **BloomEconomicBook's R1000 monthly membership runs 961–1,010**, not "~960–975"; **Visual Pattern Genre's membership band is 2,730–3,079**, not "~2,900–3,000", and it has 366 probe dates, not 372.
14. **13F's CSV citations used data-row numbering** — add 1 to every line (the values quoted were correct). The whole Early Warning weekly-series block was cited +2 lines off. `bt_config.py` citations missed by 7–9 lines. These are wrong-pointer/right-target defects.
15. **Production's BQL cells:** the 2,293-holding formula is at `sheet6 I1`, not A7 (A7 is the string "BR"); both BQL strings carry a **leading space** (`holdings(' ACWI US Equity')`); the BDH anchor is `A3`, not B3, and the dominant variant is `Dts=H, cols=1;rows=60` (363 of 374 formulas), so "identical across sheets" is false; the workbook has 11 BDH field sheets, not 12; `MXDK Index` is **not** in Value Country Model (it belongs to `Country Index Tickers.xlsx`); `PX_LAST` and `FUND_TYP` are `_FV` array formulas, not BDP; the 33 BDP cells are dead `#NAME?` cached errors, not live.
16. **QScreen Original's opportunity workbook DOES contain mnemonics** (`SALES_REV_TURN, IS_EPS, CASH_AND_MARKETABLE_SECURITIES, P/B, P/E, BEST analyst revisions, SHORT_INT, BDVD` …) — the "no mnemonics" claim was refuted, and the headline "only 3 of 10 repos touch Bloomberg" was inconsistent with its own consumer list (4).
17. **GDM `free_fields` has 35 mnemonics, not 34.** The 92-parquet and 83-field-file counts both measure correctly but different things.
18. **VOLUME FRAMING RETRACTED.** The raw inventory called the prior ledger figure stale and "roughly double". Both compare unequal windows: ~6.1k over 14 days (≈436/day) vs 11,922 over 26 days (≈459/day) — a +5% daily rate, not a doubling. Same for keepalive. **The load is flat; only the window grew.** Keepalive is nevertheless the largest request-count consumer on the terminal, and the raw "~50k trivial pings" framing understated it.
19. **GDM's 624 ReferenceDataRequest rows are not "batches of 25 names"** — sizes run 1–250 (100-names ×201, 20 ×182, 25 ×145, 50 ×72, 250 ×14) with `n_fields` varying across 1/13/17/28. GDM is 94.7% HistoricalDataRequest anyway (11,298 hist vs 624 refdata).
20. **Repo2Dataset is a snapshot, not a byte-copy.** The News files match byte-for-byte; the BloomEconomicBook `.py` files differ, and the directory names differ too.

**Dependencies added (missed by the raw inventory)**
21. **`verify_slot_rolls.py`** (`Global Data Mart/sources/futures/tools/`) — a real `bbg.hist` `FUT_CUR_GEN_TICKER` puller over 4 roots × 4 slots. Currently unrun (VM unreachable 2026-07-25) but a genuine billed-quota call site inside GDM.
22. **T2 Econ is not indirect-only** — `Step One Create T2Master.py:524` reads `Country Bloomberg Data Master T.xlsx` directly and is wired in at `Run Complete Pipeline.py:61`.
23. **`Country Index Total Returns to 1959.xlsx`** — a BDH-carrying workbook (34 formulas, start 1959-12-31) in the same Master Database directory. And the **LT Growth** sheet (carries IN090 and a distinct 34-index panel) inside the T2 workbook.
24. **`MacroState_2026_09_06`** (created 2026-09-06) inside T2 Factor Timing Fuzzy freezes ASADO's `T2 Bloomberg Master.xlsx` — a second, ASADO-owned Excel surface consumed from the T2 cluster.
25. **200-week-quality's missing call sites:** `prod_rebalance.py:95-106` is the live order driver and runs a Bloomberg preflight; `bt_hedge_ratio.py` (Russell/SP index TR), three NDX/XNDX vol-hedge backtests, `prod_vs_gqetx.py` (GQETX GMO fund), and test-script call sites. The claim called `prod_rebalance.py` "the one live driver" while omitting it from `entry_points`.
26. **Production's archived BDP lineage:** 25 `Schwab AA IRA_*.xlsx` workbooks (2024-08 → 2025-08) with 91–673 `_xll.BDP` calls each, plus archived `Country Value Strategy` variants carrying up to 709 BDP + 34 BDH + 5 BQL each.
27. **WSH's second BQL probe** (`test_company_events_bql.py`); **ASADO's two live probe scripts** (`regime_factor_selection/_discover_ip_tickers.py`, `_discover2.py`); the **ASADO experiments consumer layer**; the **BloombergGPT test/archive call sites**; **OpusBloomberg's test call sites**.
28. **BloomEconomicBook's dead archive copy** in `A Complete/Repo2Dataset` — recorded explicitly so a future A-Complete scan does not double-count BEB as a second consumer.

**The single most important methodological correction**
29. The raw sweep's headline — that the Master Database workbook feeds "the whole T2 Factor Timing family" — was correct but **incomplete in its own consumer list**: it enumerated 2 T2-family consumers when at least 4 more read the same workbook (T2 Factor Timing Fuzzy Value, T2 Factor Timing Fuzzy Long Short, T2 Econ, GDELT Factor Timing Fuzzy Daily), plus a second reader inside the Daily repo. The cluster should not have been treated as complete for that dependency. It is fully enumerated in the Consumers table above.

**Corrections that cut the other way (claims in the raw inventory that the verifiers upheld):**
- GDM's 6,784-name vintage, 85-field v4 catalog, 4 PIT slices, 63 futures roots, 16 macro tickers, 41,349 eco events, 11,922 ledger rows, 57,126 mnemonics, 30-second keepalive, September's 5,007 unique securities and the fourth quota incident (2026-09-06, cleared 09-07) all reproduce.
- Every false-positive exclusion held: Futures, Quantconnect, Macrosynergy, GMO, Trading Deepseek, SMT_Backtest are genuinely not consumers.
- Muse, Bloomberg Leak Audit and QScreen have zero Bloomberg call sites.

---

## Open uncertainties

1. **T2 Mega Factor Conditioning Variables.xlsx is absent from disk**, so the field set of its `Data from bloomberg` sheet could not be determined. The reader code in `T2-Mega-Factor-Timing-V2` is real; the fields are unknown and are recorded as such rather than guessed.
2. **Are the Master Database workbooks still being refreshed by hand?** The T Daily and T workbooks have mtime 2026-08-31, which suggests recent use, but there is no refresh log and the frozen variant dates to 2026-02-24. The Production workbooks are more clearly stale: the current `Country Value Strategy.xlsx` per-position BDP cells are `#REF!`-broken, while the 2024 archive has intact formulas.
3. **ASADO's monthly collectors' full ticker tables were not enumerated** — only universe sizes and representative tickers. The authoritative lists are the `COUNTRY_*` constants in `scripts/collect_bloomberg.py:155-520`.
4. **13F's exact CUSIP universe size** is a runtime value (`len(distinct CUSIPs)`); 30,473 comes from the quota log, not from the database. Reconciling the prior "idle since 07-31" against the log's 2026-05-28 would require opening a 2 GB SQLite DB, which was not done.
5. **WSH PX_OPEN universe conflicts:** the docstring says 5,120, the ledger and the on-disk parquet say ~1,105. The ledger figure is reported; the conflict is unresolved.
6. **ASADO monthly pipeline scheduling** — no launchd/cron entry exists; "manual" is inferred from the absence of a scheduler and last run 2026-08-09.
7. **Weather a nightly window flag overrides the ASADO loop collectors' defaults** was not verified; the windows quoted are the scripts' defaults.
8. **VPG/Global Data Mart quota attribution is unreconciled:** the cron triggers GDM's `refresh_trading_data.py`, but its ledger timestamps (2026-09-01T05:00–05:16 −07:00) sit ~2 h off the cron.log entries (07:00:01 start) that claim to have run it in that window. Worth resolving before booking quota.
9. **`bdib()`/intraday bars** — the prior inventory said they have no production consumer; this audit did not re-verify and makes no claim either way. The only intraday artifact found is an orphan IBKR MCP export.
10. **BloombergGPT's ETF count actually pulled is unknown** — the master list has 121 rows but the single run produced 3–4 KB outputs.
11. **`Research`'s decade notebooks imply deeper history** than the two in-repo pull logs (2018 and 2022 starts). The notebooks were not executed, so only the observed range is reported.
12. **Two machine-generated VPG files disagree:** `ray_ticker_union.json` says `net_new_to_pull=7,845` / `already_on_disk_r1000=3,187` while `equities_manifest.json` says `net_new_universe=7,847`. A 2-name discrepancy, unresolved.

---

## The one-paragraph bottom line

The largest Bloomberg surface in the estate is **not** a blpapi pipeline — it is a **manual Excel workbook pair** (`Country Bloomberg Data Master T*.xlsx`, ~1,292 BDH + 204 BDP cells over 34 countries, 290 distinct securities daily, history from 1999-12-31) read by at least nine T2-family repos and refreshed by hand as recently as 2026-08-31. The second largest is **Global Data Mart**, the real ingest layer (6,784-name frozen research vintage, 69M fundamental rows, 29.6M price rows, 63 futures roots), and the largest *request-count* consumer is **BloombergGPT's keepalive** (47,363 rows in the master ledger, ~95k field hits). The genuinely Bloomberg-proprietary, hardest-to-replace items are the **credit OAS indices LF98OAS/LUACOAS**, the **ECFC economist survey**, **BQL sovereign rating history via `issuerof()`**, **BQL `company_events`**, and the **`fundsuniv` hedge-fund database**. Migration prior art already exists and should be read first: `Muse/blp_free` and `direnv/bloomberg_free_replacements.md`.

---

### Files

- This report: [/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/BLOOMBERG-DATA-INVENTORY.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/BLOOMBERG-DATA-INVENTORY.md)
- Canonical table: [/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.parquet](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.parquet)
- xlsx twin: [/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.xlsx](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/bloomberg_dependency_inventory.xlsx)
- Builder script: [/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/20260910_factset_replacement/build_inventory_table.py](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/build_inventory_table.py)
- Source audit artifact (read-only): `/private/tmp/claude-501/-Users-arjundivecha-Dropbox-AAA-Backup-A-Working-direnv/28fea873-3744-4020-aaab-9f867d0e1b7e/tasks/w4j7t2vtp.output`
