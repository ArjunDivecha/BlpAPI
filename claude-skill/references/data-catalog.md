# Bloomberg Data Catalog — What Exists & How to Address It

Compiled 2026-06-11 from Bloomberg's Core Developer Guide, community sources (xbbg/pdblp/blp docs,
library guides), and verified usage across Arjun's repos. Field mnemonics are stable, but when in
doubt verify via the field search service (see below) — entitlements vary.

## Services map (what address to open)

| Service | Purpose | Key request types |
|---|---|---|
| `//blp/refdata` | The workhorse: reference, historical, intraday, screening | `ReferenceDataRequest`, `HistoricalDataRequest`, `IntradayBarRequest`, `IntradayTickRequest`, `BeqsRequest` |
| `//blp/bqlsvc` | BQL queries (screening, holdings, point-in-time) — **needs EXCEL unlock**, see bql.md | `sendQuery` |
| `//blp/apiflds` | Field discovery (FLDS<GO> equivalent), **73,159 fields measured 2026-08-08** (not "24,000+" — see fields.md) | `FieldSearchRequest`, `FieldInfoRequest`, `FieldListRequest`, `CategorizedFieldSearchRequest` |
| `//blp/instruments` | Security/ticker discovery (SECF<GO> equivalent) | `instrumentListRequest`, `curveListRequest`, `govtListRequest` |
| `//blp/mktdata` | Real-time/delayed streaming subscriptions (per-sub `interval=N` → server-side N-second conflation) | subscription topics |
| `//blp/tasvc` | Technical-analysis studies (DMI, MACD…) | `studyRequest` |
| `//blp/exrsvc` | Saved SRCH searches + BI grids (=BSRCH) | `ExcelGetGridRequest` |
| `//blp/mktvwap` | Real-time VWAP subscriptions | subscription topics |
| `//blp/mktbar` | Real-time streaming OHLC bars | subscription topics |
| `//blp/mktdepthdata` | L2 order book — **B-PIPE only**, not DAPI | subscription topics |
| `//blp/mktlist` | Option/futures chains — **B-PIPE only**, not DAPI | chain requests |

Machine-readable master copy of this map (every service URI + operation, maintained by xbbg
with codegen): `external/xbbg_bloomberg_services.toml`.

## The yellow-key universe — ticker construction

Security string = `<topic> <yellow key>`, optionally with exchange/pricing-source qualifier.
Eleven yellow keys: Govt, Corp, Mtge, M-Mkt, Muni, Pfd, Equity, Comdty, Index, Curncy, Client.

### Equity
- Composite: `AAPL US Equity`, `VOD LN Equity` (US/LN = composite exchange codes)
- Primary-exchange: `AAPL UW Equity` (NASDAQ), `IBM UN Equity` (NYSE), `7203 JP Equity` (Tokyo)
- By identifier: `/cusip/037833100`, `/isin/US0378331005`, `/bbgid/BBG000B9XRY4`
  - CUSIP prefix-addressing also resolves foreign CINS codes (letter prefix G/N/H/M/Y/L) — ~14% of 13F CUSIPs are CINS (proven in 13F repo)
- ETFs and mutual funds use the Equity key: `SPY US Equity`, `VFINX US Equity`
- Hedge funds use fund IDs as Equity tickers (e.g. `GW2001F US Equity`) — 13F repo
- INDX_MEMBERS returns `"AAPL UW"` style — strip exchange code, append `" US Equity"` (200-week-quality)

### Index
- Market indices: `SPX Index`, `RIY Index` (Russell 1000), `RAY Index` (Russell 3000), `NDX`, `MXWO`, `NKY`
- Volatility: `VIX Index`, `VIX3M Index` (VIX3M history from 2002 on BBG vs 2011 on yfinance)
- Credit OAS: `LF98OAS Index` (US HY OAS, from 1994), `LUACOAS Index` (US IG OAS, from 1990) — better than FRED's BAML series, whose free window silently shrank to ~3 years
- Economic releases: `NFP TCH Index`, `CPI YOY Index`, `GDP CQOQ Index`, `INJCJC Index`, `NAPMPMI Index` — suffix encodes transform (TCH=total change, YOY, CHNG)
- Macro per-country tickers (yields, CDS, PMI, M2, policy rates, consensus): see proven-tickers.md — naming is per-country idiosyncratic, no universal pattern

### Govt / Corp
- Generic on-the-run: `GT10 Govt`, `CT10 Govt`; specific issues `T 4 ⅛ 02/15/34 Govt`
- For some EM countries, price tickers fail and you must use `GT***Y Govt` generics with field `YLD_YTM_MID` (Malaysia, Philippines, Saudi Arabia, Turkey — ASADO)
- Sovereign CDS live on **Corp**: `FRANCE CDS USD SR 5Y D14 Corp` (see proven-tickers.md for the D14 gotcha)

### Curncy
- Spot: `EURUSD Curncy`, `USDJPY Curncy`
- Forwards: `EUR1M Curncy`; NDFs: `IDR1M Curncy`
- Vol surface: `EURUSDV1M Curncy` (ATM vol), `EURUSD25R1M` (risk reversal), `EURUSD25B1M` (butterfly)
- Swap rates: `USSW10 Curncy`, `ADSWAP10 Curncy`, `EUSA10 Curncy` — per-currency naming, see proven-tickers.md

### Comdty
- Generic Nth nearby: `CL1 Comdty` (WTI front, auto-rolls), `CO1` (Brent), `GC1` (gold), `NG1`
- Most-active: `CLA Comdty`
- Specific month: `CLZ6 Comdty` (month codes F G H J K M N Q U V X Z + year digit;
  F=Jan G=Feb H=Mar J=Apr K=May M=Jun N=Jul Q=Aug U=Sep V=Oct X=Nov Z=Dec)
- Full chain via `bds("CL1 Comdty", "FUT_CHAIN")`
- **Custom-roll term-structure tickers** (what GFUT<GO> settings encode):
  `<root> <N> <roll_type>:<roll_days><roll_months>_<roll_adjustment> Comdty`
  e.g. `C 5 A:00_0_N Comdty` = corn 5th generic, roll type A, no offset, no adjustment.
  ✅ Grammar VERIFIED live 2026-06-12 (`CL1 R:03_0_N Comdty` and `C 5 A:00_0_N Comdty` both resolve).
  Roll types: A (with active), B (at best), D (fixed day), F (first notice), N (relative to
  expiry), O (at open interest crossover), R (relative to delivery). Roll adjustments:
  D (difference), N (none), R (ratio), W (weighted). Terminal docs: `GFUT<GO>`,
  `DOCS #2072138<GO>`. Construction logic: pullit `futures_ticker()` + BBGsymbols `rolls`
  dataset (see external-sources.md). Plain `CL1` uses your GFUT defaults — pin the roll
  explicitly in production so results don't depend on terminal settings.
- ICE energy contracts month-code/ticker sheet archived: `external/pdf/ice-futures-on-bloomberg.pdf`

## Finding tickers programmatically — //blp/instruments

```python
svc = session.getService("//blp/instruments")
req = svc.createRequest("instrumentListRequest")
req.set("query", "BALTIC DRY")
req.set("yellowKeyFilter", "YK_FILTER_INDX")  # or _EQTY, _GOVT, _CORP, _CURR, _CMDT, _NONE...
req.set("languageOverride", "LANG_OVERRIDE_NONE")
req.set("maxResults", 20)
# response: "results" -> array of {security, description}
```
Working reference implementation: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT/scripts/secf.py`

## Field discovery — //blp/apiflds

```python
svc = session.getService("//blp/apiflds")
req = svc.createRequest("FieldSearchRequest")
req.set("searchSpec", "purchase of common stock")
# Parse: msg.getElement("fieldData").getValueAsElement(i).getElement("fieldInfo")
#        -> mnemonic, description, datatype, categoryName, documentation, overrides
```
Gotchas (proven in BloomEconomicBook):
- `FieldSearchRequest` does NOT accept a `maxResults` element (raises an error) — parse all results
- Mnemonics live under `fieldInfo.mnemonic`, not at top level
- `FieldInfoRequest` accepts either mnemonics (`PX_LAST`) or alpha-numeric IDs (`pq005`)
- A field showing in FLDS<GO> may still return nothing over DAPI (entitlement-gated, silent)

Local curated field databases (faster than the API for browsing):
- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT/Production Data/Bloomberg Master Field List.xlsx` — 3,674 curated fields with annotations
- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT/Production Data/Comprehensive_Bulk_Fields.xlsx` — 530+ BDS bulk fields
- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT/Production Data/Expanded_Field_Catalog.xlsx` — extended list with definitions

## Request types beyond ref/hist

### IntradayBarRequest / IntradayTickRequest (//blp/refdata)
- Bars: `eventType` ∈ {TRADE, BID, ASK}, `interval` 1–1440 minutes, `startDateTime`/`endDateTime` **in GMT**
  (format `%Y-%m-%dT%H:%M:%S`); returned bar timestamps are also UTC — convert to exchange TZ
  yourself (see `external/xbbg_exchanges.toml` for session windows).
- **ONE security per request** — no batch form; loop and throttle.
- Ticks: `eventTypes` repeatable (TRADE, BID, ASK, BID_BEST, MID_PRICE, …), include flags for condition/exchange/broker codes
- **Retention wall: ~140 days** for ticks (some entitlements ~240 for bars). You cannot backfill older intraday data — harvest continuously and back it up.
- ⚠️ **`eventType=TRADE` returns regular-trading-hours bars only.** For pre/post-market you must
  request `BID`/`ASK` event types (no extended-hours TRADE bars over DAPI), and those requests are
  slow (>10s in Excel; size timeouts accordingly). (SO 79664271, confirmed in Excel BDH BarTyp.)

### BeqsRequest — Bloomberg Equity Screening (//blp/refdata)
```python
req = refdata.createRequest("BeqsRequest")
req.set("screenName", "Frontier Market Stocks with 1 billion USD Market Caps")
req.set("screenType", "GLOBAL")          # GLOBAL = Bloomberg samples, PRIVATE = your saved EQS screens
# point-in-time: override fieldId="PiTDate", value="20240519"
```
Experience (200-week-quality): availability/reliability varies by screen and subscription tier —
exploratory tests had mixed results; INDX_MEMBERS + ref_batch filtering proved more deterministic.
Full guide: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT/BEQS_SCREENING_GUIDE.md`
Reference implementation: `matthewgilbert/blp` `BlpQuery.beqs()` (screen_name, screen_type
PRIVATE|GLOBAL, overrides for PiTDate) — see external-sources.md.

### BSRCH — saved SRCH searches & BI templates (//blp/exrsvc, ExcelGetGridRequest)
The fixed-income / commodity counterpart to BEQS — runs saved Terminal SRCH searches and
Bloomberg Intelligence data templates via the API. **Not //blp/refdata** — open `//blp/exrsvc`
and create an `ExcelGetGridRequest`:
```python
svc = session.getService("//blp/exrsvc")
req = svc.createRequest("ExcelGetGridRequest")
req.set("Domain", "FI:SRCHEX.@COCO")        # "FI:<your saved SRCH name>" or example screens
# overrides go in as name/value pairs, e.g. LIMIT (results cap), BIKEY (BI template key)
```
- Domain forms: `FI:<SRCH name>` (your saved fixed-income searches), `BI:<template>` (Bloomberg
  Intelligence grids — need a `BIKEY` override; set `LIMIT` high, e.g. 20000, to avoid the
  ReachMax truncation warning).
- Equivalent to Excel `=BSRCH(...)`. Reference implementation: `MarekOzana/polars-bloomberg`
  `BQuery.bsrch()` (see external-sources.md).
- This is the only API route to commodity/FI SRCH results — there is no "BondsScreenRequest".
- ✅ **Verified working over the Parallels DAPI bridge 2026-06-12** (FI:SRCHEX.@COCO smoke
  test) — see lessons.md and `research/bloomberg_discovery.py` Phase E.

### Technical Analysis Service (//blp/tasvc) — server-side studies
Run SMAVG/RSI/MACD-style studies server-side instead of pulling raw history and computing
locally. Request type `studyRequest`; exact element paths (from xbbg's live-tested example,
`crates/xbbg-core/examples/tasvc.rs`):
```python
svc = session.getService("//blp/tasvc")
req = svc.createRequest("studyRequest")
# price source (historical EOD variant):
#   priceSource.securityName                                = "ES1 Index"
#   priceSource.dataRange.historical.startDate              = "20260117"   (YYYYMMDD)
#   priceSource.dataRange.historical.endDate                = "20260216"
#   priceSource.dataRange.historical.periodicitySelection   = "DAILY"
# study (one *StudyAttributes group per indicator):
#   studyAttributes.smavgStudyAttributes.period              = 20
#   studyAttributes.smavgStudyAttributes.priceSourceClose    = "PX_LAST"
#   — or — studyAttributes.rsiStudyAttributes.period/priceSourceClose for RSI, etc.
```
Docs: §5.17–5.20 of `external/pdf/blpapi-core-developer-guide.pdf` and §7.8 of the 2.54
guide. Modern implementation: **xbbg ≥ v0.11 (Jan 2026) "BTA support"**. Alternative for
breadth-style work: BQL `smavg(period=200)` (see bql.md PIT-breadth pattern).

### HistoricalDataRequest options (Excel BDH ↔ API elements)

| Excel | API element | Values (* default) |
|---|---|---|
| Per | `periodicitySelection` | DAILY*, WEEKLY, MONTHLY, QUARTERLY, SEMI_ANNUALLY, YEARLY |
| — | `periodicityAdjustment` | ACTUAL, CALENDAR*, **FISCAL** (required for fundamentals — see fields.md) |
| Days | `nonTradingDayFillOption` | NON_TRADING_WEEKDAYS*, ALL_CALENDAR_DAYS, ACTIVE_DAYS_ONLY |
| Fill | `nonTradingDayFillMethod` | PREVIOUS_VALUE*, NIL_VALUE |
| Currency | `currency` | ISO code — FX-converts the series |
| QtTyp | `pricingOption` | PRICING_OPTION_PRICE, PRICING_OPTION_YIELD* (debt) |
| CDR | `calendarCodeOverride` | 2-char country calendar code (daily only) |
| Points | `maxDataPoints` | keeps last N points |
| UseDPDF | `adjustmentFollowDPDF` | TRUE* — if TRUE the three flags below are IGNORED |
| CapChg | `adjustmentSplit` | splits, spin-offs, stock dividends, rights |
| CshAdjNormal | `adjustmentNormal` | regular cash dividends |
| CshAdjAbnormal | `adjustmentAbnormal` | special dividends, return of capital |

Fully unadjusted prices: set `adjustmentFollowDPDF=False` and all three adjustment flags False.

### Overrides mechanics (general)
```python
ov = req.getElement("overrides").appendElement()
ov.setElement("fieldId", "END_DATE_OVERRIDE")
ov.setElement("value", "20100101")
```
- **Date override values must be `YYYYMMDD` strings** — ISO dashes fail silently or error.
- Useful named overrides (all verified in community wrappers):
  - `REFERENCE_DATE=20200715` on `... Curncy` pairs → historical SETTLE_DT / PX_LAST as-of a date via BDP
  - `USER_LOCAL_TRADE_DATE=20241014` on bonds → SETTLE_DT for a hypothetical trade date
  - `EQY_FUND_CRNCY=SEK` + field `CRNCY_ADJ_PX_LAST` → currency-converted price in one BDP call
  - `MLI_DATE=20150831` on ICE/ML index tickers (e.g. `EN00 Index` + `MLI_OAS`) → **point-in-time
    index analytics via BDP** — a history mechanism for index-level fields that have no BDH series
  - `BEST_FPERIOD_OVERRIDE=1BF/2BF/...` on BEST_* fields → forward estimate periods
- Discover which overrides a field accepts: FieldInfoRequest (`//blp/apiflds`) returns an
  `overrides` element per field; or FLDS<GO> on the Terminal.

## Cross-cutting gotchas

- **Per-security vs per-field errors**: a multi-security request never fails wholesale. Each
  `securityData` may carry `securityError` (BAD_SEC) and each valid security may carry
  `fieldExceptions` (BAD_FLD). A "successful" RESPONSE can be riddled with per-row failures —
  always iterate both, or you silently get short/NaN frames.
- **Snapshot ≠ history**: many fields work in ReferenceDataRequest but have no time series and
  return nothing in HistoricalDataRequest (static/descriptive/bulk/estimate fields). Check field
  type via FieldInfoRequest before assuming history exists.
- **Bulk fields must go through BDS parsing**: `INDX_MWEIGHT`, `DVD_HIST_ALL`, `OPT_CHAIN`,
  `FUT_CHAIN` return empty if requested as scalars.
- **Point-in-time pitfalls**: standard fundamentals return latest *restated* values. For true PIT
  use BQL point-in-time, the BEQS `PiTDate` override, or model the reporting lag yourself
  (fundamentals publish 60–120 days after fiscal period end).
- **Chunk sizes**: keep ReferenceDataRequest to ~100–500 securities (BBG class uses 50–100);
  hist requests batch fine via one HistoricalDataRequest with many securities (see bbg.py
  `hist_batch`) — N securities = 1 round-trip, and 1 hit per (security, field) pair regardless of
  date range.
- **Timezone**: intraday datetimes are GMT in the API even though Excel shows local time.
- All values come back as strings via the BBG class (`getElementAsString`) — convert downstream.
