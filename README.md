# OpusBloomberg

Bloomberg BLPAPI connection library for macOS via Parallels.

## Files

| File | Purpose |
|---|---|
| `bloomberg_connect.py` | Auto-setup: starts bbcomm, port forwarding, firewall, tests connection |
| `bbg.py` | Reusable `BBG` class and `bloomberg_setup()` for any script |
| `quota_guard.py` | Terminal-wide quota circuit breaker, incident evidence, notification and status/clear CLI |
| `__init__.py` | Package init for cross-repo imports |
| `CLAUDE.md` | AI assistant instructions for using this library from other repos |
| `claude-skill/` | The `bloomberg-skill` Claude skill (symlinked into `~/.claude/skills/`) + knowledge base |
| `claude-skill/references/` | **Bloomberg knowledge base**: data catalog, proven tickers, field reference, BQL guide, limits, append-only lessons log, repo index |
| `bloomberg-api-staying-within-limits.md` | Full guide to API quotas and how to stay under them |
| `.venv/` | Conda environment (Python 3.12, blpapi, pandas, numpy, etc.) |

## Knowledge Base (claude-skill/references/)

Built 2026-06-11 by mining all Bloomberg-using repos (13F, ASADO, 200-week-quality,
BloomEconomicBook, Market Top, BloombergGPT) plus external documentation; substantially
expanded 2026-06-12 via a multi-source deep-research push (see
`outputs/deep-research-report-2026-06-12.md`, local only):

- `data-catalog.md` — what data exists: full services map (incl. BSRCH `//blp/exrsvc`, technical-analysis `//blp/tasvc`), yellow-key & futures roll-ticker construction, request types, overrides catalog, field/ticker discovery
- `fields.md` — proven field mnemonics by category + naming gotchas (DVD_YILD!, FISCAL periodicity, …)
- `proven-tickers.md` — verified ticker maps: 34-country bond yields/CDS/OIS/WIRP/PMI/M2/ECFC/ETFs, FX forwards/NDFs, vol & credit indices (+ flagged unverified candidates: CDX/iTraxx)
- `bql.md` — BQL over blpapi: the EXCEL unlock, grammar, screening, holdings, point-in-time, capacity rules
- `bql-extended.md` — verified BQL parameter names (yield_type/duration_type/spread_type), CDS/curves/ratings/returns/axes/segments patterns, 27 verified test queries, 50+ function catalog
- `limits.md` — condensed quota rules, real-world budgets, community batch-size heuristics
- `lessons.md` — **append-only lessons log** (the learning mechanism: every new gotcha gets appended here)
- `repo-index.md` — where the working Bloomberg code lives across repos
- `external-sources.md` + `external/` — curated & archived external artifacts: 2,500-item BQL field-popularity parquet, Bloomberg services-map toml (from xbbg), BLPAPI developer guides (2.54 + Core v1.6), BQL factsheets, exchange/econ/FX-vol ticker CSVs, offline BQL GitBook

## Usage From This Repo

```bash
# Step 1: Open Bloomberg Terminal on Windows (Parallels)
# Step 2: Run the connection script
conda run -p .venv python bloomberg_connect.py
# Step 3: Use BBG in your scripts
conda run -p .venv python bbg.py  # runs built-in tests
```

## Usage From Any Other Repo

```python
import sys
sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
from bbg import BBG, bloomberg_setup

bloomberg_setup()  # run once per session

with BBG() as bbg:
    data = bbg.ref("AAPL US Equity", ["PX_LAST", "NAME"])
    history = bbg.hist("SPX Index", "PX_LAST", "20250101", "20260201")
```

Run scripts with the conda env:
```bash
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python your_script.py
```

## Terminal-Wide Quota Hard Stop

Every `BBG` connection and request checks
`outputs/BLOOMBERG_HARD_STOP.json`. When Bloomberg returns a recognized daily,
monthly, realtime-field, blocked-request, or BQL compute-capacity marker,
OpusBloomberg:

1. saves the exact response and request context under `outputs/quota_incidents/`;
2. creates the hard-stop sentinel atomically;
3. displays a macOS notification;
4. raises a non-retryable error; and
5. blocks subsequent `BBG`, `connect()` and `bloomberg_setup()` calls across projects.

Check status without making a Bloomberg call:

```bash
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
  python quota_guard.py status
```

Clearing is deliberately explicit and archives the sentinel. Do it only after
the applicable reset or Bloomberg support confirmation:

```bash
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
  python quota_guard.py clear --confirm CLEAR \
  --reason "Bloomberg confirmed access is safe"
```

Raw BLPAPI/BQL consumers that do not use `BBG` must call
`assert_bloomberg_calls_allowed()` immediately before `sendRequest()` and
`record_quota_breach(...)` on a matching response. The Global Data Mart frozen
research-vintage loader is wired this way.

## Connection Architecture

```
macOS Python ──TCP:8194──> Windows 11 VM (IP auto-detected)
                               │ port forward (netsh)
                           bbcomm.exe (127.0.0.1:8194)
                               │
                           Bloomberg Terminal → Bloomberg Servers
```

**VM IP is auto-detected.** Parallels networking can switch between shared mode
(`10.211.55.x`) and bridged mode (`10.0.1.x`). The `BBG()` class and
`bloomberg_connect.py` detect the correct IP automatically by querying
`ipconfig` on the VM and testing TCP connectivity.

## Installed Packages

`blpapi 3.25.12.1`, `pandas`, `numpy`, `openpyxl`, `matplotlib`, `scipy`

```bash
# Add more:
conda install -p .venv -c conda-forge <package>
```

## Results & Coverage

This is a connectivity library, not a research project. It is the Bloomberg data access layer used by ASADO and other downstream repos.

**ASADO Production Usage (Program 6, as of 2026-05):**

| Category | Countries | Variables | Date Range |
|----------|-----------|-----------|------------|
| Bond Yields (2Y, 5Y, 10Y, 30Y) | 26/34 | 4 | 2000-01 → 2026-03 |
| CDS Spreads (5Y) | 15/34 | 1 | 2000-10 → 2026-03 |
| Breakevens (10Y) | 6/34 | 1 | 2000-01 → 2026-03 |
| OIS 10Y Swap Rates | 17/34 | 1 | 2000-01 → 2026-03 |
| WIRP Implied Rates | 25/34 | 1 | 2000-01 → 2026-03 |
| ECFC Consensus (GDP, CPI) | 26/34 | 2 | 2010-01 → 2026-03 |
| PMI (Manufacturing, Services) | 19/34 | 2 | 2020-10 → 2026-03 |
| M2 Money Supply YoY | 13/34 | 1 | 2000-01 → 2026-03 |
| ETF Passive Flow (11 variables) | 26/34 | 11 | 2010-01 → 2026-03 |

**Total: 98,129 rows, 28 variables across 34 countries** per monthly ASADO run. Connection auto-detects Parallels VM IP across both shared (10.211.55.x) and bridged (10.0.1.x) networking modes.

---
Last Updated: 2026-05-23
