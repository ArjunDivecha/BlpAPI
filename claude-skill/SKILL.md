---
name: bloomberg-skill
description: Use this skill for ANY Bloomberg data task in Arjun's repos — connecting, finding what data exists, choosing tickers/fields, writing pull scripts, debugging BLPAPI/BQL, and staying within API limits. It enforces the OpusBloomberg connection flow (macOS+Parallels) and carries a knowledge base of proven tickers, fields, and lessons learned across all repos.
---

# OpusBloomberg BLPAPI Skill

Use this skill whenever the user asks to fetch Bloomberg data, connect to Bloomberg, find out
whether data exists on Bloomberg, debug BLPAPI/BQL, write Bloomberg-powered scripts, or use
Bloomberg **ASKB** to discover how to access data (then fetch it over DAPI — see
`references/askb-discovery.md`).

## Knowledge base (read the relevant file BEFORE writing code)

| File | Read it when… |
|---|---|
| `references/data-catalog.md` | deciding what data exists / how to address it (services, yellow keys, request types, ticker & field discovery, BDH options, overrides) |
| `references/fields.md` | choosing field mnemonics (proven fields by category, naming gotchas, fundamentals/FISCAL mechanics, BDS bulk families) |
| `references/proven-tickers.md` | pulling country macro, ETFs, indices, CDS, rates — verified ticker maps; reuse these, don't guess |
| `references/bql.md` | screening, holdings, point-in-time, server-side aggregates (EXCEL unlock, grammar, capacity rules) |
| `references/bql-extended.md` | **read this before writing BQL**: verified parameter names (yield_type/duration_type/spread_type), CDS via BQL, curve analytics, ratings, total return, 27 copy-paste test queries, full function catalog, issuance fields |
| `references/global-equities.md` | all-countries/all-stocks work: universe sizing, PIT membership (and the MSCI wall), listing/ADR mechanics, big-universe quota math |
| `references/limits.md` | planning pull volume; ALWAYS before a big batch job |
| `references/lessons.md` | debugging anything surprising — check if it's a known gotcha first |
| `references/repo-index.md` | finding existing working code to copy from |
| `references/external-sources.md` | needing external docs/data: archived exchange-code CSV, econ/FX-vol ticker CSVs, BLPAPI schema PDFs, BQL fact sheets (in `references/external/`), plus vetted links (OpenFIGI quota-free ID resolution, official docs, community guides) |
| `references/askb-discovery.md` | using Bloomberg **ASKB** to discover a data-access recipe and then fetch it over DAPI — the ASKB→DAPI workflow, the macOS↔guest HTTP MCP bridge (setup/repair), `askb_status`/`askb_discover` tools, caveats, troubleshooting |

**Learning rule:** when you discover a new gotcha, workaround, working ticker pattern, or
field behavior, APPEND it to `references/lessons.md` (dated, with repo and fix) and, if broadly
useful, fold it into the relevant reference file. New verified tickers go in
`proven-tickers.md`. This is how the knowledge base improves — do it in the same session you
learn the lesson.

## Required source of truth for connection mechanics

- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/bbg.py`
- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/bloomberg_connect.py`
- `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/CLAUDE.md`

Do not invent alternate setup flows.

## Non-negotiable workflow

1. Bloomberg Terminal must already be open and logged in on the Windows 11 Parallels VM.
2. Run code with the shared env (not project-local env):
   `conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python ...`
3. In cross-repo scripts, import exactly via the OpusBloomberg path:

```python
import sys
sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
from bbg import BBG, bloomberg_setup
```

4. Call `bloomberg_setup()` once per session before creating `BBG()`. A transient first-attempt
   Step-7 timeout may retry once inside the shared setup. A `BloombergQuotaError` or active
   hard-stop sentinel must never be retried or bypassed.
5. Use `with BBG() as bbg:` for all requests.
6. Probe connectivity (`bbg.ping()` or `bbg.ref("AAPL US Equity", "PX_LAST")`) before broad pulls.
7. **Test any NEW ticker/field with a 1-security pull before a batch run** — new tickers cost
   monthly quota and Bloomberg's naming is inconsistent (see proven-tickers.md).
8. For batch jobs: incremental atomic caching (resumable), append-only quota logging, and a
   timestamped backup of any existing Bloomberg data before overwriting.

## Canonical usage pattern

```python
import sys
sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
from bbg import BBG, bloomberg_setup

bloomberg_setup()

with BBG() as bbg:
    snap  = bbg.ref("AAPL US Equity", ["PX_LAST", "NAME"])
    batch = bbg.ref_batch(["AAPL US Equity", "MSFT US Equity"], ["PX_LAST"])
    hist  = bbg.hist("SPX Index", "PX_LAST", "20250101", "20260201")
    panel = bbg.hist_batch(tickers, "PX_LAST", "20200101", "20260601",
                           periodicity="MONTHLY")          # N tickers = 1 request, 1 hit each
    rows  = bbg.bds("AAPL US Equity", "DVD_HIST_ALL")      # bulk/tabular fields
    bars  = bbg.bdib("SPY US Equity", "2026-08-07 13:30:00",
                     "2026-08-07 20:00:00", interval=60)   # intraday bars — times are UTC
    ent   = bbg.entitlements()                             # seat diagnostic, sends no request
```

`bdib` times are **UTC** and intraday retention is far shallower than daily history; an
intraday sweep is priced like a ref-loop, not like `hist`. `entitlements()` returns
`applies: False` on this DAPI seat — that is expected, not a failure (see lessons.md 2026-08-09).

## Debug order (when a pull fails)

1. Check `references/lessons.md` — is this a known gotcha (misleading BQL auth error, silently
   blocked field, INDX_MEMBERS PIT trap, DVD_YILD spelling…)?
2. Re-run setup in the shared env:
   `conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/bloomberg_connect.py"`
3. Check the log: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/connection_log.txt`
4. Minimal re-test: `BBG().ref("AAPL US Equity", "PX_LAST")`.
5. If it's a quota error (`#N/A Daily Capacity`, `#N/A Limit`, -4001/-4002): **STOP — do not
   retry** (see limits.md). Inspect the local hard stop with `python quota_guard.py status`;
   do not make a probe call while it is active.
6. Field returns nothing? Verify the mnemonic via `//blp/apiflds` FieldSearchRequest or the
   master field list xlsx (see fields.md), and check snapshot-vs-history applicability.

## Guardrails

- Do not switch to plain `blpapi.Session(...)` unless the user explicitly asks for low-level
  code or the task needs a service BBG doesn't wrap (//blp/bqlsvc, //blp/apiflds,
  //blp/instruments) — and then copy a reference implementation from repo-index.md. Raw
  request code must call `quota_guard.assert_bloomberg_calls_allowed()` immediately before
  `sendRequest()` and `quota_guard.record_quota_breach(...)` on a matching response.
- Do not use project-specific virtualenvs for Bloomberg calls.
- Do not skip `bloomberg_setup()` in cross-repo execution.
- If data is empty or errors, report which setup/debug step failed and the exact command used.
- FAIL IS FAIL: no silent fallbacks, no simulated data.
