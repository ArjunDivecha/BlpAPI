# API Limits — Condensed Operating Rules

Full guide: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/bloomberg-api-staying-within-limits.md`

## The four caps

| Limit | Threshold | Reset | Error |
|---|---|---|---|
| Daily API hits | ~500,000/day per terminal (1 hit = 1 security × 1 field per refresh) | Midnight **US Eastern** (9pm Pacific) | `#N/A Daily Capacity`, `-4001` |
| Monthly unique securities | proprietary; plan for ~4,000–7,000 new IDs/month | 1st of month | `#N/A Limit`, `-4002` |
| Concurrent RT fields | 3,500 open subscriptions | drop subs | `NA Limit`, `-3001` |
| BQL compute capacity | undocumented monthly server budget | calendar month | `#N/A BQL Compute Capacity` |

## Cardinal rules

1. **A quota error means STOP, not retry.** Retries deepen the breach and can trigger
   preemptive throttling (`#N/A Review`). Detect via text scan: "daily capacity", "dly lmt",
   "mth lmt", "bql compute capacity", "request is blocked", "#N/A", -4001/-4002.
2. **Repeat queries on a security already used this month are FREE** against the monthly
   unique-ID counter. The first pull of a new ticker is the expensive one → prefer tickers in
   proven-tickers.md; test new tickers one at a time before batch runs.
3. **hist is cheap, ref-loops are expensive**: a HistoricalDataRequest costs 1 hit per
   (security, field) pair regardless of date range — 300 months of monthly data = 1 hit.
   Hit math for ref: `hits = securities × fields × refreshes`.
4. **BQL aggregates beat BDH-then-pandas** by ~95%+ (send the question, get the answer).
5. Limits are per-terminal, not per-account — another machine doesn't reset them.

## Observed real-world budgets (13F quota logs, 2026-05)

- One big BQL universe query (11,760 funds × 5 fields) ≈ 58,800 hits ≈ 11.8% of daily cap
- Sustainable: ~8–10 heavy BQL pulls/day; scripts default to max 5–6
- CUSIP mapping 30,473 securities × 9 fields = 274k hits = half a day's budget — chunk across days
- Monthly fund return history: 313 funds = 313 hits (trivial)

## Mandatory engineering pattern

Every Bloomberg-pulling script: (a) logs each call to an append-only quota CSV
(timestamp, script, operation, estimated_hits, rows, elapsed, status), (b) caches results
incrementally with atomic writes so runs are resumable, (c) skips already-fetched data,
(d) backs up existing Bloomberg data before overwriting (timestamped copy — see global CLAUDE.md).
Reference: `13F/scripts/quota_log.py`.

## Community heuristics (web research 2026-06-12, corroborating university library guides)
- Rule of thumb for bulk historical pulls: keep a single batch under **~5,000 rows × 40
  columns** — community-established safe envelope, not an official number.
- An `#N/A Limit` (monthly unique-securities) breach can disable data export for ALL users
  on the terminal for the remainder of the calendar month — another reason quota errors are
  STOP-not-retry.
