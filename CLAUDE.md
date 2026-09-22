# CLAUDE.md

Guidance for Claude Code (claude.ai/code) working in this repository. Global rules
(light mode, doc headers, `file://` links, FAIL IS FAIL, Bloomberg-data backups) live
in `/Users/arjundivecha/Dropbox/AAA Backup/CLAUDE.md` and are not repeated here.

## Purpose

OpusBloomberg is the Bloomberg data-access layer for **every** Bloomberg-using repo Arjun
owns (ASADO, 13F, 200-week-quality, Market Top, BloomEconomicBook, and others import it via
`sys.path`). It is two things: (1) a small connectivity library that bridges macOS Python
`blpapi` to a Bloomberg Terminal running inside a Parallels Windows 11 VM, and (2) a curated
**Bloomberg knowledge base** under `claude-skill/references/`. The public surface
(`BBG`, `bloomberg_setup`, `connect`) is a shared interface — **do not change its signatures**;
downstream repos import it by absolute path.

## Architecture map (load-bearing files, absolute paths)

- `/Users/.../OpusBloomberg/bbg.py` — the `BBG` session class (`ref`, `ref_batch`, `hist`,
  `hist_batch`, `bds`, `ping`), typed error classes (`BloombergError`,
  `BloombergQuotaError`), `detect_vm_ip()`, and `bloomberg_setup()`. This is the module
  downstream repos import.
- `/Users/.../OpusBloomberg/quota_guard.py` — terminal-wide quota circuit breaker. It stores
  exact incidents under `outputs/quota_incidents/`, activates
  `outputs/BLOOMBERG_HARD_STOP.json`, notifies macOS, and blocks all later requests until an
  explicitly reasoned clearance.
- `/Users/.../OpusBloomberg/bloomberg_connect.py` — one-time plumbing: 7-step `connect()`
  (VM check → Terminal check → start bbcomm → port forward → firewall → TCP test → live pull),
  logs to `outputs/connection_log.txt`.
- `/Users/.../OpusBloomberg/__init__.py` — re-exports `BBG` and `connect` for package imports.
- `/Users/.../OpusBloomberg/claude-skill/` — the installed `bloomberg-skill` (symlinked from
  `~/.claude/skills/bloomberg-skill`). `SKILL.md` + `references/` are the knowledge base.
- `/Users/.../OpusBloomberg/bloomberg-api-staying-within-limits.md` — full API-quota guide.

## Knowledge base — claude-skill/references/

Built 2026-06-11 from all Bloomberg-using repos + external docs; expanded 2026-06-12 via deep
web research. Before any Bloomberg data task, read the relevant file: `data-catalog.md` (what
exists: services incl. BSRCH/tasvc, ticker/override construction), `fields.md` (proven
mnemonics + gotchas), `proven-tickers.md` (verified 34-country macro/ETF/index maps),
`bql.md` + `bql-extended.md` (the EXCEL unlock, grammar, verified queries, capacity),
`global-equities.md` (universe sizing, MSCI membership wall), `limits.md` (quota rules),
`lessons.md` (append-only gotcha log), `repo-index.md` (working code across repos),
`external-sources.md` + `external/` (archived corpus incl. the BQL field parquet and
services-map toml). **Learning rule:** every new gotcha/workaround/verified ticker gets
APPENDED to `references/lessons.md` (dated, with repo + fix) in the same session it's learned.

## Commands

All Bloomberg code MUST run under the shared conda env at `.venv`
(**verified 2026-07-06: Python 3.12.12, blpapi 3.25.12.1**):

```bash
# Full connection setup (must have Terminal open + logged in on the Parallels VM first)
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python bloomberg_connect.py

# Built-in end-to-end tests (ref, ref_batch, hist, ping against a live Terminal) — this is the suite
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python bbg.py

# Offline circuit-breaker tests (makes no Bloomberg calls)
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python -m pytest -q tests

# Status is local-only; exit 2 means the hard stop is active
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python quota_guard.py status

# Add a package (env is shared by every downstream repo — be conservative)
conda install -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" -c conda-forge <package>
```

`bloomberg_connect.py` and `bbg.py` were **verified working 2026-07-06 13:45** (full 7-step
pass, AAPL live pull, VM IP `10.211.55.3`) per `outputs/connection_log.txt`; they were **not
re-run this session** (a live pull requires the Terminal). There is no lint/pytest config and
**no mock mode** — verification = running against a live Terminal, and per FAIL-IS-FAIL do not
add a mock. (Offline unit tests of the *pure* parsing/quota logic — no live data — are welcome
and proposed in FABLE.md; that is not a mock.)

## Data locations (absolute paths)

- Connection log: `/Users/.../OpusBloomberg/outputs/connection_log.txt` (append-only; ~800 KB).
- Knowledge-base binaries: `/Users/.../OpusBloomberg/claude-skill/references/external/`
  (~23 MB of parquet/PDF/CSV, tracked in git).
- `outputs/` is **gitignored**; anything you must keep goes elsewhere or gets committed explicitly.

## The budget gate (2026-09-21) — every Bloomberg request goes through it

`budget_gate.py` refuses a request **before it is sent** when it would spend quota nobody
approved. It was built after a one-off option-chain pull added 2,602 contracts to September
2026's count (5,007 → 7,610) and Bloomberg answered with a `-4002` that blocked the terminal.
The ledger logged that pull perfectly; logging is not a budget.

- **Two entry points, one gate.** `bbg.py`'s `BBG._send_request` calls it, and
  `opus_blpapi_hook.py` patches `blpapi.Session` itself at interpreter start (via
  `.venv/lib/python3.12/site-packages/opusbloomberg_gate.pth`) so scripts that `import blpapi`
  directly are gated too. `python opus_blpapi_hook.py check` confirms the patch.
  **Any Bloomberg script must run under this `.venv`** — another interpreter is ungated.
- **Rules** (`budget_config.json`): monthly ceiling 3,800 distinct securities (Eastern month);
  daily ceiling 450,000 hits; each caller (project directory, or script name outside
  `A Working/`) may add 150 new non-recurring names a month. Names already touched this month
  are free. "Recurring" = touched in both previous months (plus `recurring_extra.json`).
- **Refusal** raises `BloombergBudgetError` (a `BloombergQuotaError`): stop, never retry, never
  work around. It does not trip the hard stop. Refusals are logged to `logs/budget_refusals.csv`.
- **Approvals are Arjun's decision, never an agent's.** Spend beyond the allowance needs
  `python budget_gate.py approve --caller ... --month YYYY-MM --names N --reason ... --confirm APPROVE`,
  run by Arjun or on his explicit instruction for that specific spend. Do not create, edit or
  enlarge approval files, `budget_config.json`, `recurring_extra.json` or `logs/gate_usage_*.json`
  to get a request through.
- **Plan before pulling:** `python budget_gate.py status`, and
  `python budget_gate.py estimate --caller "<project>" --securities-file names.txt` to see whether
  a list would pass before writing the pull.
- There is deliberately no switch that turns the gate off.
- **Options have a much harder gate (2026-09-22).** Every option contract (each strike ×
  expiry) is a separate security to Bloomberg's monthly meter, so one chain is hundreds of
  new names. New option contracts get no free allowance, never count as recurring, and are
  not covered by ordinary approvals. They need
  `python budget_gate.py approve-options --caller ... --month YYYY-MM --contracts N --reason ... --confirm "APPROVE OPTIONS"`
  (Arjun's decision). The month's total may not pass `options_monthly_ceiling` (100 contracts)
  without `--override-ceiling`. BQL that reaches options (`options(...)`, `opt_*`/`chain_*`
  fields) is refused unless that approval also has `--bql`. Listing a chain with
  `bds(underlying, "OPT_CHAIN")` is one security and passes; pick the few strikes you need.
- **The gate's name count is a floor, not the true meter.** Bloomberg told Arjun (2026-09-22)
  that the monthly limit is weighted by data *salience*. Credit quality and complicated derived
  data cost far more than price and volume. The gate counts every name at weight 1, so treat
  new-name pulls of ratings, credit, estimates, or derived fields as expensive even when they
  pass. A salience metric is an open task. See the bloomberg-skill `references/limits.md`.

## Conventions & gotchas (do not rediscover)

- **All values come back as strings** (`getElementAsString`) — callers convert. Prefer the
  batch methods: one request for N securities mirrors Excel BDH batching, one round-trip not N.
- **VM IP is auto-detected, never hardcoded.** Parallels flips subnets (shared `10.211.55.x`,
  bridged `10.0.1.x`) and also exposes link-local `169.254.x` / Hyper-V `172.x` to ignore.
- **`bloomberg_setup()` sometimes fails on the first attempt** (Step-7 test pull times out).
  It retries exactly once internally — do not add more retries.
- **The Step-2 Terminal-process check is a heuristic only** — `prlctl tasklist` can miss
  Terminal processes in another Windows session while pulls still work; Step 7 is the real gate.
- **BQL: use `BBG().bql(expr)` / `bql_frame(expr)`** (added 2026-09-21) — gated, BQL-scoped hard stop,
  EXCEL unlock built in, `responseExceptions` raised. Never open a raw `//blp/bqlsvc` session.
  Background: open `//blp/bqlsvc`,
  `sendQuery`, set `clientContext.appName = "EXCEL"`. Without it you get a misleading "User not
  authorized to use BQL" that is NOT an entitlement problem. Ref: `13F/scripts/screen_hedge_funds_bql.py`.
- **`FUND_HOLDINGS` / `FUND_ALL_HOLDINGS` / `CURRENT_PORT_HOLDINGS` / `INDX_MWEIGHT_HIST` via
  `bds()` are silently BLOCKED** over this API (0 rows, no error, even for SPY). Use BQL `holdings(...)`.
- **Quota errors mean STOP, not retry.** `#N/A Daily Capacity` = 500k daily hits; `#N/A Limit`
  = monthly unique-securities cap; retries deepen the breach. `BloombergQuotaError` is raised
  and is non-retryable by contract. A matching response also activates the terminal-wide
  `quota_guard.py` sentinel; do not bypass or delete it. Full guide:
  `bloomberg-api-staying-within-limits.md`.
- **Batch error contract:** `ref_batch`/`hist_batch` map a bad ticker to `{"error": ...}` /
  empty list so one bad name doesn't kill the batch. Single-ticker `hist`/`bds` raise instead.
  Preserve both behaviors.
- **conda-run heredoc gotcha** (commit 346f0fd) and **bqlsvc returns JSON strings** (commit
  56db3a1) — see `lessons.md` for the exact workarounds.

## Modifying this library

Treat `.venv` and the `BBG` API as a public interface — don't break signatures or the env for
downstream repos. After changes, update `README.md` and, if the usage pattern changed,
`claude-skill/SKILL.md` and the parent CLAUDE.md's Bloomberg section (keep them in sync).
Raw `blpapi` consumers are gated by `opus_blpapi_hook.py` as long as they run under this
`.venv`; new code should use `BBG` rather than raw `blpapi`. Never add a second path to
Bloomberg that skips `budget_gate.gated_send`.

## Current state

- **Active standing infrastructure**, connection verified working today (2026-07-06).
- **Uncommitted working-tree changes** exist on `bbg.py`, `bloomberg_connect.py`, and three
  skill files (`claude-skill/SKILL.md`, `references/lessons.md`, `references/proven-tickers.md`),
  plus untracked `references/askb-discovery.md`. Review/commit these before large edits.
- **Known issue (see FABLE.md P0):** VM-IP resolution is implemented twice with divergent
  logic — `bbg.py:detect_vm_ip()` (lines 136-203) accepts `169.254.x`/`172.x` and hardcoded
  fallbacks; `bloomberg_connect.py:check_vm_running()` (lines 97-176) filters them and refuses
  fallbacks. `BBG(host=None)` uses the looser path, so it can silently bind to a stale IP.


## Cross-session messaging

Claude Code sessions can message each other directly. `ListAgents` (or `/list-agents`, `/peers`)
lists reachable sessions; `SendMessage` delivers plain text to one by name. Same-machine delivery
uses a local socket; cross-machine is reply-only via Remote Control. Use it to hand off a finding
to a session working elsewhere instead of relaying it through the user. A message is text only —
never conversation history or files; to share full context, resume the session instead.
