# BQL over BLPAPI — Screening, Holdings, Point-in-Time, Aggregates

> ⚠️ **Before writing any BQL query, check `bql-extended.md` first** — it has verified parameter
> names, CDS/curve/rating/return patterns, and 27 copy-paste test queries (sbctreasury, 2026-06-12).
> Critical corrections: `yield(yield_type=YTW)` not `type=`, `duration(duration_type=modified)` not
> `type=`, `bondsuniv(Active)` lowercase/no-named-params, rating filter via `.source_scale` not string.

BQL (Bloomberg Query Language) runs server-side: you send a query, you get back the *answer*,
not the inputs. This is the single biggest quota saver and the only way to get fund holdings
over this API. The `bql` Python package only works ON the terminal host — over the network you
must use raw blpapi against `//blp/bqlsvc` with the EXCEL unlock below.

## The EXCEL unlock (mandatory)

```python
svc = session.getService("//blp/bqlsvc")        # open //blp/bqlsvc, not refdata
req = svc.createRequest("sendQuery")
req.set("expression", bql_string)
try:
    req.getElement("clientContext").setElement("appName", "EXCEL")   # <-- THE unlock
except blpapi.NotFoundException:
    pass   # some blpapi versions lack the element; try anyway
session.sendRequest(req)
```
Without `appName="EXCEL"` Bloomberg returns *"User not authorized to use BQL. Please contact
customer service."* — a misleading error that is NOT an entitlement wall, just a missing field.

Response parsing: each message via `msg.toPy()` →
`results[<field>] = {"idColumn": {...}, "valuesColumn": {...}, "secondaryColumns": [...]}`.
Errors arrive in a top-level `responseExceptions` array (not Python exceptions) — always check.
`name()` comes back as the literal column name `"name()"`.

Reference implementations:
- `13F/scripts/screen_hedge_funds_bql.py` — screening, session mgmt, parsing (~370 lines)
- `13F/scripts/build_historical_fund_rankings.py` — annual chunking, capacity detection, caching
- `Market Top/mtrs/data_loaders.py:343-449` — point-in-time index breadth pattern

## Grammar

```
let( #metric = total_return(calc_interval=range(2021-05-18,2026-05-18)); )
get( name(), #metric, fund_typ, cntry_of_domicile )
for( filter( fundsuniv(['All','Primary']),
             fund_typ == 'Hedge Fund' and cntry_of_domicile == 'US' ) )
with( mode=cached )
```
- `filter(universe, condition)` — push screens server-side; `get()` only iterates survivors
- `let(#x = ...)` — define once, reuse without re-fetching
- Aggregates: `avg() std() zscore() rank() group() last() first()` — return scalars, not vectors
- `fill=prev` — fill NAs server-side (CRITICAL for calendar dates, see gotcha below)
- `with(mode=cached)` — reuse Bloomberg's server-side cache for identical queries
- Universes: `members('SPX Index')`, `members('SPX Index', dates=D)` (point-in-time),
  `fundsuniv(['All','Primary'])`, `holdings(...)`, `filter(...)`

## Proven patterns

### Fund screening (13F)
- `fundsuniv(['All','Primary'])` → ~11,760 US primary hedge funds; `['Active','Primary']` → ~464.
  **Use 'All' for historical analysis** — 'Active' bakes in survivorship bias.
- Filter eligibility by `fund_incept_dt <= lookback_start` or trailing returns are meaningless.
- `total_return(calc_interval=range(start,end))` for trailing-window returns; loop by year with
  one query per year (`--chunk-size 1`) to spread compute load.

### Point-in-time index breadth (Market Top — % of SPX members above 200d MA)
```
get( avg(group(if(px_last(dates=D, fill=prev) >=
              smavg(period=200, dates=D, fill=prev), 1.0, 0.0))) * 100 )
for( members('SPX Index', dates=D) )
```
- One query per month-end D; ~0.3s each; 461 months ≈ 2–3 min total.
- ⚠️ **`fill=prev` is MANDATORY** on both px_last and smavg: without it, weekend/holiday
  month-ends return 100.0 garbage (smavg collapses to NaN with no trading bar). 30% of months
  were contaminated before this fix.
- A single full-history rolling query (500 members × 25y × 200d window) exceeds BQL request
  size limits — chunk by date.

### Holdings (the FUND_HOLDINGS workaround)
`FUND_HOLDINGS`/`FUND_ALL_HOLDINGS`/`CURRENT_PORT_HOLDINGS`/`INDX_MWEIGHT_HIST` via bds() are
silently blocked over DAPI (0 rows, no error). Get holdings via BQL `holdings('SPY US Equity')`
with the EXCEL unlock, or the Excel `=BQL(...)` add-in. (Note: holdings BQL returns deeply
nested structures — budget parsing time.)

### Point-in-time fundamentals / membership
- `members('SPX Index', dates=range(2010-01-31, 2025-12-31), frq=M)` — historical membership in
  one call, eliminates survivorship bias without a per-month loop (mind compute capacity).
- BQL fundamentals support as-known-on-date semantics — preferred over restated BDH pulls for
  backtests.

## Capacity & engineering rules (13F production experience)

- **Two separate budgets**: the ~500k/day hit cap AND an undocumented monthly "BQL Compute
  Capacity" (≈ universe × fields × dates). A big universe query (11,760 funds × 5 fields ≈
  58,800 hits) also burns compute capacity.
- Observed sustainable cadence: **~8–10 heavy BQL pulls per day**; default to max 5–6.
- Daily cap resets at **midnight US Eastern** (9pm Pacific), not local midnight.
- Capacity error detection — scan exception text for: "daily capacity", "dly lmt", "mth lmt",
  "bql compute capacity", "request is blocked", "#N/A", codes -4001/-4002. On match: **STOP,
  never retry** (retries deepen the breach). Transient errors: retry once.
- Timeouts: 120s default, 300s for heavy ranking pulls; 180s for per-date breadth queries.
  `blpapi.Event.TIMEOUT` = stop polling (may indicate capacity block).
- Log every call to an append-only quota CSV (timestamp, script, operation, estimated_hits,
  rows, elapsed, status, notes). Pattern: `13F/scripts/quota_log.py`, logs at
  `13F/data/bql_quota_log.csv`. Hit estimate = securities × fields.
- Cache everything: server-side `with(mode=cached)` + client-side CSV/parquet per chunk, written
  immediately (atomic, resumable). Skip already-fetched data on re-runs.
- Per-date/per-chunk failures: log a warning and continue; don't let one bad date kill the run.
