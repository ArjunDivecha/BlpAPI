# Bloomberg Field Reference — Proven Fields by Category

Fields marked ✅ are confirmed working in Arjun's repos (source repo in parentheses).

**Field discovery, offline-first:** the FULL catalog — 57,126 fields with descriptions,
datatypes, categories, and per-field override lists, harvested from //blp/apiflds — lives at
`external/bloomberg_field_catalog.parquet`. Search it BEFORE any live FieldSearchRequest:
```python
import pandas as pd
df = pd.read_parquet("/Users/arjundivecha/.claude/skills/bloomberg-skill/references/external/bloomberg_field_catalog.parquet")
df[df.description.str.contains("short interest", case=False)][["mnemonic","description","datatype","overrides"]]
```
**⚠️ MEASURED COVERAGE: that catalog holds 78.0% of the field universe.** Audited 2026-08-08 by
`research/bloomberg_field_audit.py`: a single `FieldListRequest` (`fieldType="All"`, docs off,
quota-free, 92 s) enumerates **73,159 unique fields** against the catalog's 57,126 — **16,094
missing**, because the catalog was built from 88 hand-written searchSpecs and therefore converges
on that lexicon, not on the catalog. Half the gap is **ARD/ARDR — As Reported Data** (7,838
unrestated financial-statement fields, the right source for point-in-time fundamentals). See
lessons.md 2026-08-08 for the full family breakdown.

**PROMOTED 2026-08-08:** `external/bloomberg_field_catalog.parquet` now holds the merged catalog
— **243,740 rows, 73,220 unique fields**, same 7 columns as before, previous version preserved as
`bloomberg_field_catalog.backup_20260808_114724.parquet`. One file again; search it as usual.
The only caveat: the 16,094 newly added rows have an EMPTY `category`, because
`FieldInfoRequest` cannot return categories (its `categoryName` array comes back empty) — only
`CategorizedFieldSearchRequest` can. So filter those rows by `mnemonic`/`description`, not
`category`, and don't read an empty category as "uncategorized". Raw gap file and the audit's
own outputs: `OpusBloomberg/outputs/discovery/field_audit_20260808_112527/`.

Other curated catalogs: `BloombergGPT/Production Data/Bloomberg Master Field List.xlsx` (3,674
fields), `Comprehensive_Bulk_Fields.xlsx` (530+ BDS fields), `external/bql_data_items.parquet`
(2,500 most-used BQL items).

## Field naming gotchas (memorize these)

| You might try | What actually works | Notes |
|---|---|---|
| `PRICE` | `PX_LAST` | no generic PRICE field |
| `MARKET_CAP` | `CUR_MKT_CAP` | CUR_ prefix mandatory |
| `DVD_YIELD` | `DVD_YILD` | ⚠️ Bloomberg spelling quirk; misspelling fails silently |
| `EPS_FWD` | `BEST_EPS` | consensus forward EPS |
| `IS_NET_INCOME` | `NET_INCOME` | (BloomEconomicBook) |
| `IS_RESEARCH_AND_DEVELOPMENT` | `IS_RD_EXPEND` | only the latter populated history (BloomEconomicBook) |
| `RETAIN_EARN` / `BS_RETAIN_EARN` | (none worked) | dropped from 200-week-quality model |
| `IS_INT_COVERAGE` | (returned None) | dropped from 200-week-quality model |
| `TRAIL_12M_EPS` (history) | `NET_INCOME` history | TRAIL_12M_EPS history sparse; NI growth vol used as proxy (200-week-quality) |
| RSI / MACD | (not simple fields) | use //blp/tasvc or compute locally |

## Price / volume / technicals
✅ `PX_LAST`, `PX_OPEN`, `PX_HIGH`, `PX_LOW`, `PX_VOLUME`/`VOLUME`, `CHG_PCT_1D`,
`MOV_AVG_50D`, `MOV_AVG_200D`, `VOLATILITY_90D`, `VOLATILITY_260D`, `BETA_RAW_OVERRIDABLE`,
`BETA_ADJ_OVERRIDABLE`, `TURNOVER`, `VOLUME_AVG_30D`, `VWAP` (`EQY_WEIGHTED_AVG_PX` takes
`VWAP_START_TIME`/`VWAP_END_TIME` overrides)

## Total return (use for backtests, not PX_LAST)
✅ `TOT_RETURN_INDEX_GROSS_DVDS` — total return index, dividends reinvested, gross of fees.
- Works for equities, ETFs, AND hedge funds (fund ID as ticker). (13F, 200-week-quality intl)
- MONTHLY periodicity: **1 hit per (ticker, field) regardless of months returned** — 313 funds ×
  300+ months cost 313 hits (13F quota log).
- Supports `currency="USD"` override for cross-country comparability (200-week-quality intl).
- Delisted securities return history up to delisting; check `MARKET_STATUS == "DLST"`.

## Valuation & size
✅ `CUR_MKT_CAP`, `PE_RATIO`, `PX_TO_BOOK_RATIO`, `EV_TO_T12M_EBITDA`, `BOOK_VAL_PER_SH`,
`EQY_SH_OUT`, `ENTERPRISE_VALUE`

## Dividends
✅ `DVD_YILD` (⚠️ spelling), `DVD_SH_LAST`, `DVD_PAYOUT_RATIO`
Bulk (BDS): `DVD_HIST_ALL` ✅ (94 records for AAPL — declared/ex/record/pay dates, amount,
frequency, type; window via `DVD_START_DT`/`DVD_END_DT` overrides), `DVD_HIST`,
`EQY_DVD_HIST_GROSS`, `EQY_DVD_HIST_SPLITS` (stock splits)

## Fundamentals (balance sheet / income / cash flow)
✅ `TOT_COMMON_EQY`, `BS_TOT_ASSET`, `BS_TOT_LIAB2`, `BS_SH_OUT`, `WORKING_CAPITAL`,
`CASH_AND_MARKETABLE_SECURITIES`, `SALES_REV_TURN`, `EBIT`, `EBITDA`, `NET_INCOME`,
`TRAIL_12M_EPS` (snapshot), `IS_EPS`, `IS_RD_EXPEND`, `CF_CASH_FROM_OPER`, `CF_FREE_CASH_FLOW`,
`CF_PURCHSE_OF_COMMN_STOCK` (buybacks — often negative; take abs), `CF_ISSUE_COM_STOCK`,
`CF_CAP_EXPEND_PRPTY_ADD`, `CF_DVD_PAID`

Ratios: ✅ `RETURN_COM_EQY` (ROE), `RETURN_ON_ASSET`, `RETURN_ON_INV_CAPITAL`, `GROSS_MARGIN`,
`OPER_MARGIN`, `PROF_MARGIN`, `TOT_DEBT_TO_TOT_EQY`, `TOT_DEBT_TO_TOT_ASSET`, `CUR_RATIO`,
`NET_DEBT_TO_EBITDA`

**Critical mechanics for fundamentals history (BloomEconomicBook, 200-week-quality):**
- Set `periodicityAdjustment="FISCAL"` + `periodicitySelection="YEARLY"` for annual fundamentals;
  omitting FISCAL returns calendar-aligned periods (wrong for non-Dec fiscal years).
- Companies report on their own fiscal calendars (AAPL=Sep, MSFT=Jun). Never use a global
  "latest date" across tickers — per-ticker forward-fill to the as-of date, else NaN storms.
  Reference fix: `200-week-quality/src/backtest/bt_compute_signals.py` (get_fundamentals_as_of).
- Fiscal overrides for snapshots: `FUND_PER` (Y/S/Q/Q1…), `EQY_FUND_YEAR` (e.g. 2024),
  `EQY_FUND_CRNCY` (currency-convert financials).
- Fundamentals are restated, not point-in-time — lag 60–120 days for backtests or use BQL PIT.
- Tested BQL PIT recipe for actual cash-flow fundamentals: combine `fa_act_est_data=a`, `fs=lr`,
  and an explicit `as_of_date=`. As-of without `fa_act_est_data=a` can return pre-release
  estimates. For as-of ranges, add `fill=prev`. When deriving a multi-field signal such as a
  Dickinson stage, availability is the maximum of the component fields' `REVISION_DATE`
  values; live tests found component lags up to 26 days. See `lessons.md` (2026-08-06).

## Consensus estimates (BEST_* family) & analyst signals
✅ `BEST_EPS`, `BEST_SALES`, plus: `BEST_TARGET_PRICE`, `BEST_PE_RATIO`, `BEST_EPS_NEXT_YR`,
`BEST_LTG_EPS`, `BEST_DPS`, `EQY_REC_CONS` (1=buy..5=sell), `TOT_BUY_REC`/`TOT_HOLD_REC`/`TOT_SELL_REC`
- Forecast period override: `BEST_FPERIOD_OVERRIDE` = `1FY`, `2FY`, `1FQ`, or absolute `2024`
- Revisions (BloombergGPT item.md research): `BEST_EPS_3MO_PCT_CHG`, `BEST_EPS_1MO_PCT_CHG`,
  `BEST_SALES_3MO_PCT_CHG`, `BEST_TARGET_PRICE_PCT_CHG_1M/_3M`,
  `EARN_REV_UP_NUM_BROKERS_1M/_3M`, `EARN_REV_DN_NUM_BROKERS_1M/_3M`
- Dispersion/conviction: `BEST_EPS_STDEV`, `BEST_EPS_HIGH/LOW`, `BEST_EPS_NUMEST`
  (require NUMEST > 5 for reliable signals; sparse on small EM indices)
- Surprises: `EARN_SURPRISE_PCT`, `EARN_BEAT_RATE_LAST_4Q`
- Many revision fields don't work at index level — pull constituents and aggregate.

## Index membership (bulk / BDS)
- ✅ `INDX_MEMBERS` — current members; returns `"AAPL UW"` style (member ticker + exchange code)
- ✅ `INDX_MWEIGHT_HIST` + override `END_DATE_OVERRIDE=YYYYMMDD` — **the** point-in-time
  membership source. ⚠️ `INDX_MEMBERS` with a date override does NOT vary by date (returns
  current members — silent survivorship bias). Weights inside INDX_MWEIGHT_HIST came back as
  `-0.000000` (unreliable) — use it as a membership list only. (BloomEconomicBook, confirmed
  failure in 200-week-quality)
- `INDX_MWEIGHT` — current members + weights

## Earnings calendar
`ERN_ANN_DT_AND_PER` (bulk), `EXPECTED_REPORT_DT`, `LATEST_ANNOUNCEMENT_DT`, `ANNOUNCEMENT_DT`
Bulk history with EPS: `EARN_ANN_DT_TIME_HIST_WITH_EPS` (announcement datetime, reported vs
expected EPS, surprise %)

## ETF / fund analytics
✅ `FUND_NET_ASSET_VAL` (NAV/share), `FUND_TOTAL_ASSETS` (AUM), `EQY_SH_OUT` (shares out, mn),
`SHORT_INT` (semi-monthly), `SHORT_INT_RATIO` (days-to-cover), `FUND_CREATION_UNIT_SIZE`,
`CREATION_FEE`, `FUND_REDEMPTION_FLAT` (ASADO ETF-flow layer, all 34 country ETFs daily 2010+)
✅ `FUND_MGR`, `FUND_MANAGEMENT_CO`, `FUND_INCEPT_DT`, `fund_typ`/`cntry_of_domicile` (BQL) (13F)
Also: `FUND_FLOW`, `FUND_EXPENSE_RATIO`, `FUND_BENCHMARK`, `FUND_PREMIUM_TO_NAV`
- ⚠️ `CENTRAL_INDEX_KEY_NUMBER` returns the fund *vehicle's* CIK, not the 13F-filing manager's
  CIK — useless for manager mapping (0/151 agreement; 13F uses fuzzy name matching instead).
- ⚠️ `FUND_HOLDINGS` / `FUND_ALL_HOLDINGS` / `CURRENT_PORT_HOLDINGS` via bds() are **silently
  blocked** over DAPI (0 rows, no error, even SPY). Use BQL `holdings()` — see bql.md.

## Fixed income
✅ `YLD_YTM_MID` (used on `GT***Y Govt` generics where price tickers fail — ASADO)
Also: `Z_SPRD_MID`, `OAS_SPREAD_MID`, `ASSET_SWAP_SPD_MID`, `DUR_ADJ_MID`, `CONVEXITY_MID`,
`YAS_RISK` (DV01), `PX_DIRTY_MID`/`PX_CLEAN_MID`, `INT_ACC`
Sovereign ratings (BDP on the 10Y govt ticker — ASADO, 32/34 countries):
`RTG_SP_LT_LC_ISSUER_CREDIT`, `RTG_SP_LT_FC_ISSUER_CREDIT`, `RTG_MOODY_LT_LC_DEBT_RATING`,
`RTG_MOODY_LT_FC_DEBT_RATING`, `RTG_FITCH_LT_LC_ISSUER_DEFAULT`, `RTG_FITCH_LT_FC_ISSUER_DEFAULT`

## Economics
On `... Index` release tickers: `ECO_RELEASE_DT_LIST` (bulk schedule),
`ECO_FUTURE_RELEASE_DATE_LIST`, `ACTUAL_RELEASE`, `BN_SURVEY_MEDIAN`/`_AVERAGE`/`_HIGH`/`_LOW`
Country macro series (CPI YoY, PMI, M2, policy rates, ECFC consensus) are plain Index tickers
pulled with PX_LAST — full verified per-country maps in proven-tickers.md.

## Classification / metadata
✅ `NAME`, `COUNTRY_ISO`, `COUNTRY_FULL_NAME`, `CRNCY`, `GICS_SECTOR_NAME`,
`GICS_INDUSTRY_GROUP_NAME`, `GICS_INDUSTRY_NAME`, `INDUSTRY_SECTOR`, `SECURITY_TYP`,
`EXCHANGE`, `ID_BB_GLOBAL` (FIGI), `TICKER`, `MARKET_STATUS` (ACTV/DLST)

PIT caveat (live GDM test 2026-08-06): these work as Bloomberg reference fields, but do not
assume the fundamental `as_of_date=`/`dates=` controls apply uniformly. Store retrieval time and
label classification metadata non-PIT unless a field-specific historical test proves otherwise.
`ID_BB_SECURITY` works as a reference field but `id_bb_security()` did not resolve in BQL.
`TOTAL_EQUITY` works as a PIT fundamental item, but may return under BQL result key `RR007`
instead of its `let` alias.

## BDS bulk-field families (BloombergGPT guides; IDs from Comprehensive_Bulk_Fields.xlsx)
- Dividend history: `DVD_HIST_ALL` ✅, `DVD_HIST`, `EQY_DVD_HIST_GROSS`, status variants
- Earnings: `EARN_ANN_DT_TIME_HIST_WITH_EPS`, `EARN_YLD_HIST`
- Splits: `EQY_DVD_HIST_SPLITS`
- Segment data (139 fields): `PG_REVENUE_VALUE`, `PG_GROSS_PROFIT_VALUE`, `PG_GROSS_MARGIN_VALUE`,
  `PG_SALES_1_YR_GROWTH_VALUE` — revenue/profit by product & geography
- Ownership (28 fields): `EQY_INST_SH_HELD`, `EQY_INST_PCT_SH_OUT`, `EQY_INST_HOLD`,
  `HISTORICAL_HOLDERS`, `EQY_INST_BUYS/SELLS`
- Corporate actions: `STOCK_BUYBACK_HISTORY`
- Historical metrics: `HISTORICAL_MARKET_CAP`, `HIST_TRR_MONTHLY`, `HIST_CALL_IMP_VOL`,
  `HIST_PUT_IMP_VOL`
- ⚠️ BDS field applicability varies by asset class — equity-only fields return nothing on
  commodities/bonds; index fields return nothing on single stocks.

## Newly discovered via catalog mining + live tests (2026-06-12)

| Field | Verdict | Notes |
|---|---|---|
| `ETF_SH_OUT_TICKER` | ✅ | String resolver: SPY → `SPYSO` — BDH that ticker for shares-outstanding history |
| `ETF_IMPLIED_LIQUIDITY` | ✅ | live value on SPY (61.4M shares) — LQA-derived tradability |
| `FOREIGN_INV_NET_AMOUNT` / `_TOTAL_BUYS` / `_TOTAL_SELLS` | ✅ Taiwan only | **Per-stock foreign-investor flow** — works on TT equities (TSMC verified), returns None on KS equities and on indices. Stock-level complement to ASADO's exchange aggregates (TAFINET etc.) |
| `AGGREGATED_FUND_FLOW` (+`_DATE`) | ✗ CLOSED | value None on SPY (BDP+BDH) and FCNTX; no overrides documented in catalog. Use `FUND_FLOW` instead — verified live on FCNTX (−1541.77) |
| `IMPLIED_BORROW`, `IMPLIED_BORROW_COST` | ✗ as tested | None on AAPL/EWY over this setup |
| `EBITDA_SURP_PERCENT` & SURP family | ✗ as tested | None on AAPL (may need earnings-window context) |
| `CDS_SPREAD_TICKER_5Y` | ✅ concept | String resolver: issuer → 5Y CDS ticker (solves the JPM→JPMCC root problem) |

Full searchable catalog (57k fields + override mnemonics): `external/bloomberg_field_catalog.parquet`.
