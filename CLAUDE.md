# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# OpusBloomberg — Bloomberg BLPAPI Connection Library

This repo is the Bloomberg data access layer for all of Arjun's repos (ASADO and others import it via `sys.path`). It is a connectivity library plus a **Bloomberg knowledge base**. Cross-repo usage instructions live in the parent CLAUDE.md at `/Users/arjundivecha/Dropbox/AAA Backup/CLAUDE.md`; the `claude-skill/` directory here is the installed `bloomberg-skill` Claude skill (symlinked from `~/.claude/skills/bloomberg-skill`) — **keep SKILL.md in sync when changing the API surface**.

## Knowledge base — claude-skill/references/

The general-purpose Bloomberg knowledge corpus (built 2026-06-11 from all Bloomberg-using repos + external docs; expanded 2026-06-12 via deep web research). Before any Bloomberg data task, read the relevant file: `data-catalog.md` (what exists, all services incl. BSRCH/tasvc, ticker/override construction), `fields.md` (proven mnemonics + gotchas), `proven-tickers.md` (verified 34-country macro/ETF/index ticker maps), `bql.md` (EXCEL unlock, grammar, capacity), `bql-extended.md` (verified BQL parameter names, CDS/curves/ratings/axes patterns, 27 test queries), `limits.md` (quota rules), `lessons.md` (append-only gotcha log), `repo-index.md` (working code across repos), `external-sources.md` (archived artifacts in `external/`, incl. the 2,500-item BQL field parquet and the Bloomberg services-map toml).

**Learning rule:** every newly discovered gotcha, workaround, or verified ticker gets APPENDED to `references/lessons.md` (dated, with repo + fix) in the same session it's learned; broadly useful facts also get folded into the relevant reference file.

## Commands

All Bloomberg code MUST run under the shared conda env at `.venv` (Python 3.12, blpapi 3.25.12.1):

```bash
# Full connection setup (7 steps: VM check → Terminal check → bbcomm → port forward → firewall → TCP test → live data pull)
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python bloomberg_connect.py

# Run the built-in end-to-end tests (ref, ref_batch, hist, ping against live Bloomberg) — this is the test suite
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python bbg.py

# Install additional packages (env is shared by every downstream repo — be conservative)
conda install -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" -c conda-forge <package>
```

There is no lint config or pytest suite; verification = running `bbg.py` against a live Terminal. Tests require Bloomberg Terminal open and logged in on the Windows 11 Parallels VM — there is no mock mode, and per the FAIL-IS-FAIL policy, do not add one.

## Architecture

```
macOS Python (blpapi) ──TCP:8194──> Windows 11 VM (Parallels, IP auto-detected)
                                        │ netsh portproxy: <vm_ip>:8194 → 127.0.0.1:8194
                                    bbcomm.exe (BLPAPI server, listens on localhost only)
                                        │
                                    Bloomberg Terminal → Bloomberg servers
```

Key facts that explain the code:

- **bbcomm.exe only listens on 127.0.0.1**, which is why the netsh port-forward exists. Port forwarding and the firewall rule persist across Windows reboots; **bbcomm does not** — `bloomberg_connect.py` restarts it via `prlctl exec`.
- **VM IP is auto-detected**, never hardcoded. Parallels switches subnets between shared (`10.211.55.x`) and bridged (`10.0.1.x`) mode. `detect_vm_ip()` in `bbg.py` queries `ipconfig` on the VM via `prlctl`, then TCP-probes each candidate IP on port 8194 (adding a portproxy rule on the fly if needed). `BBG()` calls it automatically when no host is passed.
- **All host-side control of Windows goes through `prlctl exec "Windows 11" cmd.exe /c ...`** — starting bbcomm, netsh, tasklist checks. `VM_NAME` and `BBCOMM_PATH` live in `bloomberg_connect.py`; `DEFAULT_PORT` (8194) and `VM_NAME` also in `bbg.py`.
- **The Step-2 Terminal process check is a heuristic only.** `prlctl` tasklist can miss Terminal processes in another Windows session while data pulls still work, so it warns and continues; the Step-7 live data pull is the authoritative gate.
- **Two layers**: `bloomberg_connect.py` (one-time plumbing setup, logs to `outputs/connection_log.txt`) and `bbg.py` (the `BBG` session class + `bloomberg_setup()`, which just imports and runs `bloomberg_connect.connect()`).

## BBG class API (bbg.py)

| Method | Bloomberg request | Returns |
|---|---|---|
| `ref(sec, fields)` | ReferenceDataRequest | `{field: value}` for one ticker |
| `ref_batch(secs, fields)` | ReferenceDataRequest | `{ticker: {field: value}}` |
| `hist(sec, fields, start, end, periodicity, currency)` | HistoricalDataRequest | `[{"date": ..., field: ...}]` (dates `YYYYMMDD` in, `YYYY-MM-DD` out) |
| `hist_batch(secs, field, ...)` | one HistoricalDataRequest for N securities | `{ticker: [rows]}`; `calendar_fill=True` mimics Excel BDH all-calendar-days fill |
| `bds(sec, field, overrides)` | ReferenceDataRequest (bulk field) | list of row dicts |
| `ping()` | AAPL PX_LAST | bool health check |

All values come back **as strings** (`getElementAsString`) — callers convert. Prefer the batch methods: one request for N securities mirrors Excel BDH batching and costs one round-trip instead of N.

## Hard-won gotchas (do not rediscover these)

- **`bloomberg_setup()` sometimes fails on first attempt** (Step-7 test pull times out). Retry once before concluding the connection is down.
- **`FUND_HOLDINGS` / `FUND_ALL_HOLDINGS` / `CURRENT_PORT_HOLDINGS` / `INDX_MWEIGHT_HIST` via `bds()` are silently BLOCKED** over this API — 0 rows, no error, even for SPY. Use BQL `holdings(...)` instead.
- **BQL works over this connection but only with the EXCEL unlock**: open `//blp/bqlsvc`, create a `sendQuery` request, and set `request.getElement("clientContext").setElement("appName", "EXCEL")`. Without it Bloomberg returns a misleading "User not authorized to use BQL" error that is NOT an entitlement problem. Reference implementation: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/scripts/screen_hedge_funds_bql.py`. Full pattern in `claude-skill/SKILL.md`.
- **API quotas: a quota error means STOP, not retry** (`#N/A Daily Capacity` = 500k daily hits; `#N/A Limit` = monthly unique-securities cap; retries deepen the breach). Hits = securities × fields per refresh; the first pull of a new ticker in a month is the expensive one, repeats are free. Full guide: `bloomberg-api-staying-within-limits.md`.
- **Bloomberg data is precious** — downstream pipelines must back up pulled data before re-running anything that overwrites it (see parent CLAUDE.md).

## Modifying this library

- The `.venv` env and the `BBG` API are shared by all downstream repos — treat both as a public interface; don't break signatures.
- Errors must fail loudly (FAIL IS FAIL): connection failures raise `ConnectionError` with actionable messages, security errors raise `ValueError`. Exception: `ref_batch`/`hist_batch` map errored securities to an `{"error": ...}` entry / empty list so one bad ticker doesn't kill a batch — preserve that behavior.
- After changes, update `README.md` and, if the usage pattern changed, `claude-skill/SKILL.md` and the parent CLAUDE.md's Bloomberg section.
