# Staying Within Bloomberg API Limits — A Practical Guide

*A field guide for quants and data engineers who use Bloomberg's Desktop API (BLPAPI / BQL) and want their pipelines to keep working all month.*

Bloomberg's Desktop API is powerful but metered. The limits aren't published as round numbers in the docs, the Terminal doesn't expose a "remaining quota" call, and you only discover the caps when a `#N/A Daily Capacity` or `#N/A Limit` starts appearing in your cells. By then, you're locked out — usually right before the data is most needed.

This guide collects the engineering practices that keep a single-user quant pipeline (screens + daily prices + monthly fundamentals on an equity universe) comfortably *under* the limits, without resorting to anything the Bloomberg Datafeed Addendum frowns on.

---

## 1. The Caps You Actually Care About

Bloomberg enforces four distinct caps on a Desktop API (DAPI) terminal. The exact numbers come from Bloomberg's API documentation and community-reported observations.

| Limit | Approximate threshold | Reset | Error code |
|---|---|---|---|
| **Daily API hits** | 500,000 hits/day per terminal (1 hit = 1 security × 1 field, per refresh) | Midnight in the Terminal's configured timezone (`TZDF <GO>`) | `#N/A Daily Capacity`, `#N/A Dly Lmt`, `-4001` |
| **Monthly unique securities** | Proprietary algorithm — plan for a few thousand unique IDs/month | 1st of next month | `#N/A Limit`, `#N/A Mth Lmt`, `-4002` |
| **Concurrent real-time fields** | 3,500 open RT fields at once | Drop subscriptions | `NA Limit`, `-3001` |
| **BQL Compute Capacity** | Undocumented monthly server-side compute budget | Calendar month | `#N/A Query Timed Out`, `#N/A BQL Compute Capacity` |

Two behavioral facts that matter more than the numbers:

1. **Limits are per-terminal, not per-account.** Logging in from a different machine does not reset them.
2. **Repeat queries on a security already used this month are free** against the monthly unique-ID counter. The *first* pull of a new ticker is the expensive one. This is the single most important fact for pipeline design.

For Arjun's Terminal, the confirmed daily reset is **midnight Pacific**, not Eastern.

### Diagnostic error reference

| Code | Meaning | What to do |
|---|---|---|
| `#N/A Daily Capacity` / `-4001` | 500k daily hits exhausted | **Stop.** Wait for midnight. Do not retry. |
| `#N/A Limit` / `-4002` | Monthly unique-securities cap breached | **Stop.** Wait for the 1st. Do not retry. |
| `#N/A Review` | Bloomberg flagged unusually high consumption velocity | Stop; review your workflow; contact Help Desk with evidence of optimization |
| `NA Limit` / `-3001` | 3,500 concurrent real-time fields exceeded | Unsubscribe inactive securities |
| `#N/A Authorization` | UUID lacks entitlement for that data tier | Check entitlement; consider delayed-data fields |
| `#N/A BQL Compute Capacity` | BQL query consumed too much server compute | Add `filter()` before `for()`; aggregate with `avg`/`std`/`last`; split by sector |
| `BAD_SEC` / `INVALID_SECURITY` | Malformed ticker | **Fix the ticker.** Do not retry blindly — retries still count. |
| `#N/A Requesting Data` | Transient async-loading state | Wait; not an error unless the session drops |

**The cardinal rule on errors: a quota error means STOP, not RETRY.** Retries deepen the breach and may trigger preemptive throttling on your terminal.

### Service-aware automatic hard stop

OpusBloomberg enforces that rule with `quota_guard.py`. A recognized marker saves the exact
response and request context under `outputs/quota_incidents/`, creates the atomic sentinel
`outputs/BLOOMBERG_HARD_STOP.json`, sends a macOS notification, and blocks the affected
service before it can send another request. Daily/monthly/realtime markers are terminal-wide;
a BQL compute-capacity marker blocks BQL while guarded `//blp/refdata` calls remain available.
Raw BLPAPI/BQL code
must participate explicitly:

```python
from quota_guard import (
    assert_bloomberg_calls_allowed, is_quota_error, record_quota_breach,
)

assert_bloomberg_calls_allowed("refdata")  # use "bql" for //blp/bqlsvc
session.sendRequest(request)
# For each raw response payload:
if is_quota_error(payload):
    record_quota_breach(
        source=__file__, operation="describe the request", payload=payload,
        context={"query_sha256": query_sha256}, service="refdata",
    )
    raise RuntimeError("Bloomberg quota hard stop; never retry")
```

`python quota_guard.py status` is local-only and safe while stopped. Clear only after the
applicable reset or Bloomberg support confirmation, using `quota_guard.py clear --confirm
CLEAR --reason '...'`; the clearance record is archived rather than deleted.

Numeric quota codes are recognized only in structured error-code fields. Do not scan arbitrary
field values for `-3001`: a valid cash-flow observation can equal `-3001.000000`.

---

## 2. Hit Math (So You Know What You're Spending)

Hits accumulate as the Cartesian product of securities × fields, per refresh:

```
hits_per_refresh = |securities| × |fields|
daily_hits       = Σ (hits_per_refresh × refreshes_per_day)
```

A few realistic scenarios:

| Workflow | Daily hits |
|---|---|
| 20 equities × 2 fields × 1-minute polling × 6.5-hour trading session | 15,600 |
| Same loop running 24×7 | 57,600 |
| 3,000-ticker × 5-field daily price update (incremental, end-of-day) | 15,000 |
| 20,000-formula Excel workbook recalculated once on open | 20,000 |
| Same workbook with auto-recalc and one stray cell edit per minute | catastrophic |

The Excel scenario is the most common accidental over-spend. See Section 6.

---

## 3. The Single Biggest Win: BQL Instead of BDP/BDH-then-pandas

BQL (Bloomberg Query Language) runs in Bloomberg's cloud. You write a *query*; it sends back the *answer*, not the inputs.

For "average P/E of the S&P 500":

```python
# ❌ Legacy approach — ~500 hits
for ticker in spx_members:
    pe = bdp(ticker, "PE_RATIO")
avg = sum(pe_list) / len(pe_list)

# ✅ BQL approach — 1 hit
result = bq.execute("get(avg(pe_ratio)) for(members('SPX Index'))")
```

For "30-day moving average for 1,000 equities":

```
❌ BDH: 1000 × 30 = 30,000 hits + local averaging
✅ BQL: avg(px_last(dates=range(-30D, 0D))) for 1,000 tickers
        → 1,000 scalars returned = 1,000 hits  (96.6% reduction)
```

A real example from a Python BQL workflow:

```python
import bql
bq = bql.Service()

query = """
let(
  #px  = px_last(dates=range(-1Y, 0D), fill=prev, currency=USD);
  #ret = #px / first(#px) - 1;
  #vol = std(returns(#px)) * sqrt(252);
)
get(last(#ret) as #total_return, #vol as #annualized_vol)
for(filter(members('SPX Index'),
           cur_mkt_cap > 10B and gics_sector_name == 'Information Technology'))
with(mode=cached)
"""
df = bql.combined_df(bq.execute(query))
```

One row per stock, two scalars. The naive BDH equivalent would be ~250 stocks × 252 days ≈ 63,000 hits.

### BQL features that save quota

- **`filter(universe, condition)`** — push the screen to the server; downstream `get()` only iterates survivors.
- **`let()`** — define a series once, reuse it across expressions without re-fetching.
- **`avg()` / `std()` / `zscore()` / `rank()` / `group()`** — return scalars or grouped aggregates instead of round-tripping vectors.
- **`fill=prev`** — fill NAs in the cloud, not locally.
- **`members('SPX Index', dates=range(2010-01-31, 2025-12-31), frq=M)`** — point-in-time historical membership in one call (eliminates survivorship bias without a per-month backfill loop).
- **`with(mode=cached)`** — reuse Bloomberg's server-side cache of intermediate results during iterative development.

### BQL Compute Capacity — the new failure mode

BQL trades raw-data bandwidth for server-side compute, and Bloomberg meters that compute separately. If you see `Response too large — apply filter() / group()` or `Request exceeded processing time limit`:

- Always wrap heavy queries in `filter(...)` before `for(...)`.
- Use `group(...)` to force aggregation into a compressed payload before transmission.
- Replace raw series with `avg()` / `std()` / `last()`.
- Split broad queries by sector, region, or date chunk.

---

## 4. Local Cache Architecture (On the Licensed PC)

Bloomberg's Datafeed Addendum explicitly **permits caching downloaded data on the same licensed PC**. Caches that leave the PC (network drives, S3, Redis on a different host, shared folders accessible by other PCs) are explicit breaches — don't do this.

### TTL by data volatility class

Different data classes have wildly different temporal decay:

| Data class | TTL | Why |
|---|---|---|
| Identifier mapping (ISIN/CUSIP/SEDOL/FIGI) | 90 days | Rarely changes for live names |
| Reference (NAME, sector, industry, exchange) | 30 days | Sector reclassifications are rare |
| Fundamentals (quarterly/annual) | 30 days OR until `LATEST_PERIOD_END_DT_FULL_RECORD` flips | Quarterly cadence |
| Index membership | 7 days (or weekly snapshot) | Reconstitutions are periodic |
| Daily prices, closed days | Permanent (append-only) | Settled EOD prices don't change |
| Daily prices, last 5 trading days | 1 day | Catches corporate-action restatement |
| Intraday | 1 day for closed sessions; none for live | Tick data rarely needs re-pulling |

### Concrete xbbg + Parquet caching

```python
import os
# MUST be set BEFORE importing xbbg, MUST stay on the licensed PC
os.environ['BBG_ROOT'] = r'C:\bbg_cache'

from xbbg import blp

# First run: queries Bloomberg, writes Parquet locally
df = blp.bdh('SPY US Equity', 'PX_LAST', '2010-01-01', '2026-05-19')

# Second run: zero Bloomberg hits, loads from Parquet
df = blp.bdh('SPY US Equity', 'PX_LAST', '2010-01-01', '2026-05-19')
```

### Gotcha: xbbg granularity collision

xbbg's cache keys on `(ticker, field, start, end)` but **does not differentiate interval granularity for intraday bars**. If you cached 1-hour candles for a date range and then request 1-minute candles for the same range, xbbg may return the 1-hour data because the temporal range "matches."

```python
# Force a fresh pull when shifting to higher frequency
intraday_min = blp.bdib('AAPL US Equity',
                        dt='2024-06-30',
                        session='regular',
                        cache=False)
```

### Incremental-update pattern (the daily-pipeline backbone)

```python
last_date = parquet_max_date(ticker, field)
new_start = next_business_day(last_date)
if new_start <= today:
    df_new = blp.bdh(ticker, field, new_start, today)
    parquet_append(ticker, field, df_new)
# Always re-pull the last 5 trading days for corp-action restatement
```

After initial backfill, a 3,000-ticker × 5-field daily-price universe spends ~15,000 hits/day — 3% of the daily cap.

### Simpler single-file alternative: joblib.Memory

```python
import joblib
import pdblp

cacher = joblib.Memory('./bbg_cache', verbose=0)
con = pdblp.BCon(port=8194, timeout=5000).start()
bdh = cacher.cache(con.bdh, ignore=['self'])
# bdh() is now transparently cached on disk by argument hash
```

---

## 5. Universe Management

- **Decouple universe definition from data pulls.** Run your screen once daily, store the result list, then feed it into every downstream pull. If every script re-screens independently, every script burns the unique-ID counter.
- **Stable universes (SPX, R3000) cost less monthly** than ad-hoc screens because IDs overlap heavily month-to-month and the "once-used-free-for-the-rest-of-the-month" rule applies.
- **Point-in-time membership for backtests:** `members('SPX Index', dates=range(...), frq=M)` in BQL returns historical constituency in one call. Avoids both survivorship bias and a per-month backfill loop.
- **Cache identifier mappings for 90 days** — ISIN/SEDOL/CUSIP/FIGI rarely change for live names, and a `BAD_SEC` from a stale ticker still costs a hit.

---

## 6. Excel Hardening

Excel is uniquely hostile to API limits because auto-recalc re-fires every formula on every workbook event. A workbook with 20,000 Bloomberg formulas burns 20,000 hits every time you open it, and 20,000 more every time you type into a blank cell.

### Six-step lockdown checklist

1. **Open a blank Excel instance first**, before opening any Bloomberg-linked workbook.
2. **Formulas → Calculation Options → Manual.**
3. **File → Options → Formulas → uncheck "Recalculate workbook before saving."**
4. **Data → Queries & Connections → right-click each connection → Properties → uncheck "Enable background refresh."**
5. **Refresh selectively** — highlight target cells and use the Bloomberg Add-in Refresh button, not F9 (which recalculates the whole workbook).
6. **Hardcode finished data** — once a time series is pulled, copy → Paste Special → Values to sever the API link. Or export to CSV.

### Architecture rules

- **Never** build a grid of individual BDP formulas mapped to dates. A 100-ticker × 250-day BDP grid is 25,000 individual requests; one BDH array formula is one logical request.
- **Rule of thumb:** never exceed ~5,000 rows × 40 columns of live API links in a single workbook. Beyond that, recalculation alone will trip the daily cap.
- **Batch and freeze** when nearing the monthly cap — pull 500 tickers, paste-values, pull the next 500. If the cap trips mid-pull, batched data is preserved.

### When Excel hangs

- Close Excel fully.
- Start Menu → Bloomberg folder → **Stop API Process** utility.
- Run **API Environment Diagnostics** to reset internal state and clear hung processes.

---

## 7. BLPAPI Per-Request Optimization

| Limit | Value | Implication |
|---|---|---|
| Per `HistoricalDataRequest` fields | 25 max | SDK auto-splits, but pre-batching avoids `MaxPendingRequests` throttle |
| Per `ReferenceDataRequest` fields | 400 max | Same |
| Per request, securities | SDK chunks in groups of 10 | Let the SDK handle it; pass the full list |

Practical tips:

1. **Install blpapi correctly.** It's not on standard PyPI:
   ```
   pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple blpapi
   ```
2. **Prefer one BDH over many BDPs.** A 5-year daily `BDH(PX_LAST)` is one logical request; the same via repeated BDP is 1,260 hits.
3. **Use overrides to push computation server-side.** `CRNCY_ADJ_PX_LAST` with `EQY_FUND_CRNCY=EUR` returns FX-translated prices in one hit instead of price + FX + local division.
4. **`periodicitySelection='MONTHLY'`** for monthly fundamentals avoids pulling 21× more rows than needed.
5. **`adjustmentSplit=True, adjustmentNormal=True`** in one request returns adjusted prices — avoids a second round-trip for dividends.
6. **Reuse sessions.** Don't open/close one per query. Use `pdblp.bopen()` or `xbbg`'s pooled sessions across the entire pull.
7. **Never poll real-time data in a `while` / `for` loop.** Use Pub/Sub subscriptions. A subscription consumes its initial quota cost once and pushes deltas thereafter; polling re-charges every tick.

---

## 8. Pre-Flight Quota Estimator

The simplest defense against accidental over-pulls is a decorator that estimates hits *before* the call and aborts if the projection exceeds a safety budget:

```python
import functools

class QuotaTracker:
    def __init__(self, daily_cap=500_000, budget_pct=0.70):
        self.daily_cap = daily_cap
        self.budget = int(daily_cap * budget_pct)
        self.used = 0

    def estimate(self, securities, fields, dates=1):
        return len(securities) * len(fields) * dates

    def guard(self, func):
        @functools.wraps(func)
        def wrapped(securities, fields, *args, dates=1, **kwargs):
            est = self.estimate(securities, fields, dates)
            if self.used + est > self.budget:
                raise RuntimeError(
                    f"Pre-flight abort: {est} hits would push usage to "
                    f"{self.used + est}/{self.daily_cap} (budget {self.budget})"
                )
            result = func(securities, fields, *args, **kwargs)
            self.used += est
            return result
        return wrapped

tracker = QuotaTracker(budget_pct=0.70)

@tracker.guard
def safe_bdh(securities, fields, **kw):
    return blp.bdh(securities, fields, **kw)
```

Set the budget to 70% of the cap so you have headroom for ad-hoc work and the inevitable "let me just check one thing" interactive session.

---

## 9. Python Wrapper Recommendations

| Wrapper | When to use |
|---|---|
| **xbbg** | Default for new code. Native Parquet cache via `BBG_ROOT`, async pool, supports BDP/BDH/BDS/BDIB/BEQS/BQL. Most actively maintained. |
| **blp** (matthewgilbert) | Robust low-level access; dictionary-style request building. Successor to `pdblp`. |
| **pdblp** | Legacy code only; no longer actively maintained. Migrate to `blp` or `xbbg`. |
| **bql** | Inside BQuant Desktop. Native BQL Service. |
| **raw blpapi** | Only when you need custom streaming subscriptions or B-PIPE app auth. |

---

## 10. Common Pitfalls That Burn Quota

1. **Excel auto-recalc on workbook open** — single biggest accidental burner.
2. **Looping `BDP` per ticker** instead of one batch — N hits vs. 1 logical request.
3. **Real-time polling in `while`/`for` loops** instead of Pub/Sub.
4. **Retry-on-everything error handling** — every retry counts. Break on `BAD_SEC` / `INVALID_SECURITY`.
5. **Infinite retry loop after `#N/A Limit`** — STOP on first quota error.
6. **Re-screening universes on every script run** instead of caching daily.
7. **Pulling fundamentals as a daily field** — use `periodicitySelection='MONTHLY'` or `'QUARTERLY'`.
8. **Pulling persistently-null fields** — audit and prune.
9. **Using `BDH` for a single most-recent point** — use `BDP`.
10. **Re-pulling reference data (NAME, sector) every run** — cache 30 days.
11. **Subscribing to RT fields you don't actually process** — counts against the 3,500 concurrent cap.
12. **Pulling ISIN/CUSIP/SEDOL via BDP every time** instead of caching the mapping table.
13. **Quoting tickers as `"AAPL"` instead of `"AAPL US Equity"`** — silently returns wrong data and still counts as a hit.
14. **BQL queries without `filter()` before `for()`** — burns BQL Compute Capacity.
15. **xbbg cache returning wrong granularity** — pass `cache=False` when shifting to higher-frequency intraday over the same date range.
16. **Leaving Bloomberg-linked workbooks open** — every recalc re-polls.

---

## 11. A Reference Daily Pipeline

```
┌────────────────────────────────────────────────────────────────────┐
│                  DAILY PIPELINE (run 00:05 local)                  │
├────────────────────────────────────────────────────────────────────┤
│ 0. QUOTA GUARD: pre-flight estimator computes Σ(|S|×|F|×days);     │
│    abort if projection > 70% of daily cap (350,000).               │
│                                                                    │
│ 1. UNIVERSE REFRESH (BQL, ~1 server call)                          │
│    members('SPX Index') ∪ members('NDX Index') ∪ BEQS('MyScreen')  │
│    → ./cache/universe/YYYY-MM-DD.parquet                           │
│                                                                    │
│ 2. REFERENCE DATA (BDP, batched 400 fields × 10 secs)              │
│    only for tickers new vs yesterday's universe                    │
│    TTL: 30 days → ./cache/reference/                               │
│                                                                    │
│ 3. DAILY PRICES (BDH, incremental from last cached date)           │
│    fields = [PX_LAST, PX_OPEN, PX_HIGH, PX_LOW, PX_VOLUME,         │
│              TURNOVER, EQY_DVD_YLD_IND]                            │
│    adjustmentSplit=True, adjustmentNormal=True                     │
│    re-pull last 5 trading days for corp-action restatement         │
│    → ./cache/prices/{ticker}.parquet (append)                      │
│                                                                    │
│ 4. MONTHLY FUNDAMENTALS (BQL, one query per sector)                │
│    fire only at month-end OR when LATEST_PERIOD_END_DT flips       │
│    let(...) get(scalars) for(universe) with(mode=cached)           │
│    → ./cache/fundamentals/YYYY-MM.parquet                          │
│                                                                    │
│ 5. FACTOR COMPUTATION (BQL where possible, else local pandas)      │
│    zscore / rank / industry-neutralization pushed to BQL           │
│                                                                    │
│ 6. QUOTA TELEMETRY (write to ./cache/quota_log.csv)                │
│    estimated_hits, returned_rows, errors, retries                  │
│    alert if 7-day MA > 70% of daily cap                            │
└────────────────────────────────────────────────────────────────────┘
```

### Decision matrix — which API for which task

| Task | Tool |
|---|---|
| Screening universe once per day | BQL `filter(members(...))` |
| Fundamentals, factors, point-in-time members, aggregations | BQL |
| Raw daily OHLCV with corp-action adjustment | BDH |
| Static reference / one-off point queries | BDP |
| Bulk arrays (index members, peer tickers, dividend schedules) | BDS |
| Real-time pricing | Pub/Sub subscriptions (NEVER `while`-loop polling) |

---

## 12. Scheduling

- **Daily cap resets at midnight in the Terminal's configured timezone.** This is *not* your OS clock or Bloomberg server time — it follows the timezone shown on `TZDF <GO>` (confirmed via Bloomberg Help Desk, May 2026). Check `TZDF <GO>` to find your exact reset time, then schedule heavy backfills for 00:01–00:05 in that zone.
- **Monthly cap resets on the 1st.** Front-load month-start backfills to preserve buffer for ad-hoc work late in the month.
- **Pre-market 4–8 AM ET** is empirically the fastest window for round-trips (less server load).

---

## Recommended Staged Rollout

**Stage 1 — Immediate (days of work, zero cost):**
1. Switch existing `pdblp` / raw `blpapi` code to `xbbg`; set `BBG_ROOT` to a local Parquet cache.
2. Migrate fundamentals and factor logic from BDH-then-pandas to BQL with `let()` / `filter()` / `with(mode=cached)`.
3. Run BEQS or BQL screen once per day; freeze the universe; pass that ID list into every downstream pull.
4. Set Excel to Manual calculation across every Bloomberg workbook; apply the six-step lockdown. Honor the 5,000 × 40 cell ceiling.
5. Add the QuotaTracker pre-flight decorator; abort if projection > 350,000.

**Stage 2 — Architectural hardening (1–2 weeks):**
6. Build a three-tier cache (in-mem LRU → SQLite-ledger + Parquet → API) with per-class TTLs.
7. Append-only incremental loaders with last-5-day re-pull window for corp actions.
8. Move heavy backfills to scheduled 00:05 local-time jobs at the start of each month.
9. Add BQL Compute Capacity guards: aggregate early, `filter()` before `for()`, `group()` for response compression.
10. Wrap xbbg intraday calls with `cache=False` when switching to higher granularity.

---

## Caveats

- The monthly unique-securities cap is determined by a proprietary Bloomberg algorithm and varies by tier. Use any community-reported number as a planning estimate, not a contract.
- BQL counts against the same shared pool as legacy BDP/BDH/BDS for the unique-ID monthly cap. Its win is that aggregations return scalars instead of vectors, which dramatically reduces *daily* hits — and separately, BQL has its own **Compute Capacity** budget that meters server-side compute time.
- The 400 / 25 / 10 chunking limits come from Bloomberg's publicly hosted Open API Core Developer Guide. Current SDK behavior matches.
- Local caching is explicitly permitted by the Datafeed Addendum **only on the licensed PC**. Network drives, S3, Redis on another host, and shared folders accessible by other PCs are explicit breach examples.
- The "Bloomberg HAPI / Web API" REST endpoints have separate rate limits and apply to Enterprise products, not DAPI/blpapi.
- All recommendations must be evaluated against the Bloomberg Agreement and Datafeed Addendum specific to YOUR license — academic, single-seat commercial, and enterprise terms differ.

---

*This guide reflects publicly documented Bloomberg API behavior and widely-adopted engineering practices. It is not affiliated with or endorsed by Bloomberg L.P. All limits and behaviors should be verified against your terminal's current entitlement.*
