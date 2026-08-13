# API Limits — Condensed Operating Rules

Full guide: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/bloomberg-api-staying-within-limits.md`

## The four caps

| Limit | Threshold | Reset | Error |
|---|---|---|---|
| Daily API hits | ~500,000/day per terminal (1 hit = 1 security × 1 field per refresh) | Midnight **Pacific** for Arjun's Terminal | `#N/A Daily Capacity`, `-4001` |
| Monthly unique securities | proprietary; plan for ~4,000–7,000 new IDs/month | 1st of month | `#N/A Limit`, `-4002` |
| Concurrent RT fields | 3,500 open subscriptions | drop subs | `NA Limit`, `-3001` |
| BQL compute capacity | undocumented monthly server budget | calendar month | `#N/A BQL Compute Capacity` |

## Cardinal rules

1. **A quota error means STOP, not retry.** Retries deepen the breach and can trigger
   preemptive throttling (`#N/A Review`). Detect via text scan: "daily capacity", "dly lmt",
   "mth lmt", "bql compute capacity", "request is blocked", and structured error codes.
   Never substring-match numeric field values: a legitimate fundamental can equal `-3001.000000`.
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
(d) backs up existing Bloomberg data before overwriting (timestamped copy — see global CLAUDE.md),
and (e) participates in the service-aware OpusBloomberg circuit breaker. `BBG` does this
automatically. Raw BLPAPI/BQL code must call `quota_guard.assert_bloomberg_calls_allowed()`
before every `sendRequest()` and `record_quota_breach(...)` on a matching response.
Reference: `13F/scripts/quota_log.py`.

Local status (no Bloomberg call):

```bash
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
  python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/quota_guard.py" status
```

An active terminal/refdata stop blocks `BBG`, `connect()` and `bloomberg_setup()` calls. A
BQL-compute-only stop blocks `//blp/bqlsvc` while allowing guarded `//blp/refdata` calls.
Do not delete the sentinel. Clear it only through `quota_guard.py clear
--confirm CLEAR --reason '...'` after the reset or Bloomberg support confirmation; clearance
is archived under `outputs/quota_incidents/`.

## Community heuristics (web research 2026-06-12, corroborating university library guides)
- Rule of thumb for bulk historical pulls: keep a single batch under **~5,000 rows × 40
  columns** — community-established safe envelope, not an official number.
- An `#N/A Limit` (monthly unique-securities) breach can disable data export for ALL users
  on the terminal for the remainder of the calendar month — another reason quota errors are
  STOP-not-retry.

## 2026-07-27 — Arjun's direct correction: a breach is NOT a throttle
> "It doesn't throttle — it cuts me off and I have to call them and beg for mercy."

Breaching the **daily** hits cap is not a soft, self-resetting degradation. Access is cut and
restoring it requires a phone call to Bloomberg. Do not describe the daily cap as the "safe"
one in contrast to the monthly unique-securities cap — both are hard, human-recoverable
failures on a terminal that all the quant work depends on.

Operating consequences:
- Quote estimated hits AND % of cap before running any pull; get sign-off on anything large.
- Pull only the securities actually needed (e.g. the ~1,360 traded names, not the full 5,120
  universe) even when the larger pull looks affordable — 0.27% of cap beats 1%.
- Prefer securities already touched this month; they are free against the monthly counter.
- Defer optional pulls to after the 1st-of-month reset rather than spending headroom.

## 2026-07-27 — A REAL BREACH HAPPENED. The monthly counter is shared terminal-wide.
One of Arjun's repos lost Bloomberg access on 2026-07-27. That same day the WSH project
consumed **88,580 of the terminal's 89,532 logged hits (99%)** and — the decisive number —
touched **5,120 NEW unique securities** in one afternoon, against a documented planning range
of 4,000-7,000 new IDs per month FOR THE WHOLE TERMINAL. July's cross-project total reached
~9,500.

**The mistake to never repeat:** checking only the daily cap (17.5% that day — comfortable)
and treating the monthly unique-ID cost as sunk because the IDs "were already spent". The
monthly pool is **shared by every repo**, so one project's universe build silently consumes
the headroom every other project needs until the 1st of the month.

Operating rules that follow:
- Before ANY pull touching securities not already used this month, state the NEW-ID count and
  get explicit sign-off. The daily-cap percentage is not the number that matters.
- **No exploratory Bloomberg calls.** A query run to test a hypothesis about API behaviour
  (rather than to obtain needed data) is never justified.
- Restrict pulls to the securities actually needed — 1,360 traded names beat 5,120 universe
  names for identical results.
- Schedule large new-ID work immediately AFTER the 1st-of-month reset.
- Cross-project visibility: quota ledgers live in several repos
  (`WSH/ledgers/`, `Economic Surprise Lab/ledgers/`, `Global Data Mart/logs/`,
  `ASADO/Data/work/loop/`). Check them ALL before a big pull, not just the current project's.
