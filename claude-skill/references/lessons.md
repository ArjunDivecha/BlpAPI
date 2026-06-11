# Lessons Learned — Append-Only Log

**Convention (this is how the knowledge base learns):** whenever a Bloomberg pull fails in a
surprising way, a field/ticker behaves unexpectedly, or you discover a workaround, APPEND an
entry here — dated, with the repo it came from and the fix. Never delete entries; mark
superseded ones with `[SUPERSEDED by YYYY-MM-DD entry]`. If a lesson is big enough to change
how everyone should work, also fold it into the relevant reference file (fields.md,
proven-tickers.md, bql.md, data-catalog.md, limits.md).

Entry format:
```
## YYYY-MM-DD — short title (repo)
Symptom: …
Cause: …
Fix: …
```

---

## 2026-06-11 — Seed entries (mined from all repos during knowledge-base build)

### Connection & environment
- `bloomberg_setup()` sometimes fails on FIRST attempt (Step-7 test pull times out). Retry once
  before concluding the connection is down. (OpusBloomberg)
- The `bql` Python package only runs ON the terminal host. Over the network, use raw blpapi
  against `//blp/bqlsvc` with the EXCEL appName unlock. (Market Top)
- Cache-first design lets the main pipeline run under a repo's own venv: prefetch Bloomberg data
  under the OpusBloomberg env once, cache to parquet, then cache hits need no Bloomberg at all.
  (Market Top)
- prlctl tasklist can miss Terminal processes in another Windows session while data pulls still
  work — the live data pull is the only authoritative connectivity test. (OpusBloomberg)

### Misleading errors
- "User not authorized to use BQL" = missing `clientContext.appName="EXCEL"`, NOT an entitlement
  problem. (13F)
- FUND_HOLDINGS family via bds() returns 0 rows with NO error even for SPY — silently blocked
  over DAPI. Use BQL holdings(). (OpusBloomberg/13F)
- A "successful" multi-security response can carry per-security securityError and per-field
  fieldExceptions — iterate both or you get silent NaN frames. (community + all repos)

### Fields that lie
- `INDX_MEMBERS` + END_DATE_OVERRIDE does NOT vary by date (returns current members → silent
  survivorship bias). Use `INDX_MWEIGHT_HIST` + END_DATE_OVERRIDE for point-in-time membership;
  but its weights come back `-0.000000` — membership list only. (BloomEconomicBook, 200-week-quality)
- `CENTRAL_INDEX_KEY_NUMBER` on funds returns the vehicle's own CIK, not the 13F-filing
  manager's (0/151 agreement). Use fuzzy name matching instead. (13F)
- `DVD_YILD` not DVD_YIELD; `CUR_MKT_CAP` not MARKET_CAP; `IS_RD_EXPEND` not
  IS_RESEARCH_AND_DEVELOPMENT; `NET_INCOME` not IS_NET_INCOME. (BloombergGPT, BloomEconomicBook)
- `TRAIL_12M_EPS` has sparse history for many names — use NET_INCOME history for growth-vol
  proxies. (200-week-quality)
- `CF_PURCHSE_OF_COMMN_STOCK` (buybacks) often arrives negative — normalize with abs().
  (BloomEconomicBook)
- Taiwan 10Y (TPGBTW10) published PRICES instead of yields for 47 days in 2011 — always
  sanity-bound yields (-5, 100] and CDS (0, 10000]. (ASADO)

### Request mechanics
- `periodicityAdjustment="FISCAL"` is REQUIRED for annual fundamentals; default CALENDAR
  misaligns non-December fiscal years. (BloomEconomicBook)
- Never use a global "latest date" across tickers for fundamentals — fiscal year ends differ
  (AAPL=Sep, MSFT=Jun). Per-ticker forward-fill to the as-of date. (200-week-quality, the v1→v2 fix)
- `FieldSearchRequest` rejects a maxResults element; mnemonics are under fieldInfo.mnemonic.
  (BloomEconomicBook)
- BQL `fill=prev` is mandatory when querying calendar dates (month-ends) — without it
  weekend/holiday dates return garbage (30% of months contaminated in Market Top breadth).
- Large hist batches (500+ securities) can time out — chunk at ~100/request, 60s timeout.
  (200-week-quality)
- HistoricalDataRequest costs 1 hit per (security, field) regardless of date range — pull full
  history, not increments, when a series is new. (13F quota logs)
- `/cusip/XXXXXXXXX` prefix addressing resolves both standard CUSIPs and foreign CINS codes
  (letter prefix G/N/H/M/Y/L — 14% of 13F universe). (13F)
- INDX_MEMBERS returns "AAPL UW" style — strip exchange code, append " US Equity".
  (200-week-quality)

### Universe & survivorship
- `fundsuniv(['All','Primary'])` (~11,760 funds) vs `['Active','Primary']` (~464): use 'All'
  for any historical analysis or you bake in survivorship bias. Filter by fund_incept_dt ≤
  lookback start. (13F)
- Without point-in-time membership, index backtests are survivorship-biased — the 200-week-quality
  backtest carries this caveat; BloomEconomicBook solved it with INDX_MWEIGHT_HIST monthly pulls.

### Capacity (see limits.md for the full rules)
- Quota errors = STOP, never retry. Detect by text scan. Daily cap resets midnight US Eastern.
- ~8–10 heavy BQL pulls/day sustainable; one 11,760-fund × 5-field query ≈ 58,800 hits.
- Log every pull to an append-only quota CSV (13F/scripts/quota_log.py pattern).

### Data sources beyond Bloomberg worth remembering
- FRED's BAML OAS series (BAMLH0A0HYM2, BAMLC0A0CM) silently shrank to a ~3-year window —
  Bloomberg natives LF98OAS (1994+) / LUACOAS (1990+) are strictly better. (Market Top)
- VIX3M on Bloomberg goes back to 2002 vs 2011 on yfinance. (Market Top)
- India foreign-flow ticker FIINNET$ matches NSDL depository data exactly. (ASADO)
