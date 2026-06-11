# Repo Index — Where the Working Bloomberg Code Lives

Each repo that uses Bloomberg, what it pulls, and the files worth copying from. When starting a
new Bloomberg task, check whether one of these already solved your problem.

## OpusBloomberg (the connection library — this repo)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg`
- `bbg.py` — BBG class (ref, ref_batch, hist, hist_batch, bds, ping) + bloomberg_setup()
- `bloomberg_connect.py` — 7-step connection plumbing (bbcomm, portproxy, firewall, live test)
- `bloomberg-api-staying-within-limits.md` — full quota guide

## ASADO (country macro panel, 34 countries × ~17 BBG variables)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/ASADO`
- **`scripts/collect_bloomberg.py`** — THE master ticker map (bonds, CDS, ratings, OIS, WIRP,
  ECFC, PMI, M2, ETFs as hardcoded dicts, ~1,100 lines, workarounds inline)
- `scripts/loop/collect_sovereign_daily_bbg.py` — most current ticker corrections (2026-06),
  per-ticker isolation, sanity guards
- `scripts/loop/collect_etf_flows_bbg.py`, `collect_consensus_bbg.py`, `collect_foreign_flows_bbg.py`
- `Bloomberg_Country_Data_Catalog.md` — 707-line reference of country-data functions/fields
- `config/etf_t2_map.json` — curated 34-country ETF map
- Patterns: hist_batch grouped by field (~1,292 pairs → ~30 requests), timestamped backups
  before overwrite, graceful per-category failure

## 13F (BQL hedge-fund screening + security master)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F`
- **`scripts/screen_hedge_funds_bql.py`** — canonical BQL client (EXCEL unlock, parsing)
- `scripts/build_historical_fund_rankings.py` — annual chunking, capacity-error detection, caching
- `scripts/build_security_master_and_prices.py` — CUSIP/CINS resolution at scale (30k IDs)
- `scripts/quota_log.py` + `data/bql_quota_log.csv` — the quota-logging pattern + real consumption data
- `AGENTS.md` — condensed Bloomberg capacity lessons
- Patterns: incremental/resumable everything, checkpoint after every unit

## 200-week-quality (US/intl equity quality model, ~$5M live portfolio)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/200-week-quality`
- **`src/bbg_extended.py`** — bulk() for INDX_MEMBERS-style array fields, hist_batch with chunking
- `src/step2_pull_data.py` — 21-field snapshot + historical pull pipeline
- `src/backtest/bt_compute_signals.py` — the fiscal-year per-ticker forward-fill fix
- `src_intl/intl_bbg.py` — hist_batch with currency="USD" override
- Patterns: ticker-format conversion (INDX_MEMBERS → " US Equity"), median-fill for missing metrics

## BloomEconomicBook (Economic Book Value backtest, PIT Russell 1000)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloomEconomicBook`
- `ebv_pipeline.py` — FieldSearchRequest field discovery + FISCAL-periodicity fundamentals
- **`fetch_riy_pit_membership.py`** — point-in-time index membership (INDX_MWEIGHT_HIST + override)
- `outputs/field_map.json` — resolved field mnemonics from a clean run
- Patterns: field resolution by search + scoring, fail-fast if no good field match

## Market Top (market-top risk score: breadth, VIX TS, credit)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/Market Top`
- **`mtrs/data_loaders.py:343-649`** — BQL point-in-time breadth (fill=prev!), VIX/credit hist
  pulls, cache-first + resumable incremental parquet pattern
- Patterns: opt-in Bloomberg flags with graceful fallback, prefetch-then-cache so main pipeline
  doesn't need the terminal

## BloombergGPT (prior art: GPT-facing BLPAPI broker — the documentation goldmine)
`/Users/arjundivecha/Dropbox/AAA Backup/A Working/BloombergGPT`
- **`Production Data/Bloomberg Master Field List.xlsx`** — 3,674 curated fields
- `Production Data/Comprehensive_Bulk_Fields.xlsx` — 530+ BDS fields
- Guides: `BLOOMBERG_FIELD_QUICK_REFERENCE.md`, `BDS_FIELD_GUIDE.md`, `BEQS_SCREENING_GUIDE.md`,
  `BATCH_REQUEST_GUIDE.md`, `FIELD_SERVICE_GUIDE.md`, `RESPONSE_SIZE_LIMITS.md`
- `scripts/secf.py` — //blp/instruments security lookup; `scripts/append_new_fields.py` — field
  catalog maintenance
- `item.md` — analyst-revision signal research (20+ revision fields)
