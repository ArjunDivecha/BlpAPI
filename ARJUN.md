# ARJUN.md — What to do with OpusBloomberg

*Fable 5, 2026-07-06. Written to you, not to an agent.*

## What this repo is worth

**Alive, and load-bearing — this is not a project, it's infrastructure.** OpusBloomberg is the
single Bloomberg pipe every other repo drinks through (ASADO, 13F, 200-week-quality, Market Top,
BloomEconomicBook, and the `bloomberg-skill` all import `bbg.py` by absolute path). It verified
a clean 7-step connection today. Nothing supersedes it and it duplicates nothing; if anything,
the ecosystem is *too* dependent on one un-tested file. The code is genuinely good — the quota
classifier, bounded response pump, and batch error contract are the FAIL-IS-FAIL policy actually
implemented. The two things holding it back are that it has **zero automated tests** and one
real **divergent-duplication bug** in VM-IP detection (see FABLE.md P0). For infra this central,
that's the whole risk surface. Treat it as a product you maintain, not a script you finished.

## Extensions ranked by value ÷ effort

1. **A one-shot CLI (`bbg ref "AAPL US Equity" PX_LAST`, `bbg hist ...`).** Right now every
   ad-hoc lookup means opening an editor and writing a `with BBG()` script. A tiny argparse
   `__main__.py` wrapping the existing `BBG` methods turns any terminal into a Bloomberg query
   box. Highest utility-per-hour of anything here. *Why now:* you do dozens of one-off pulls;
   this pays back the first day. *First step:* add `__main__.py` dispatching to `ref/hist/bds`.
   *Reuses:* `BBG` as-is, the `.venv`.

2. **A quota-budget ledger.** Your own `limits.md` says a quota breach is catastrophic and
   non-retryable (500k daily hits, monthly unique-security cap). Yet nothing tracks consumption —
   you find out by hitting the wall mid-run. Have `BBG` append `{ts, securities×fields, method}`
   to `outputs/quota_ledger.jsonl`, plus a `bbg budget` command that sums the month against the
   caps in `limits.md`. *Why now:* one blown monthly cap costs you days of blocked access across
   *every* repo. *First step:* a decorator on `ref_batch`/`hist_batch` that appends a line.
   *Reuses:* the numbers already documented in `claude-skill/references/limits.md`.

3. **`to_dataframe()` on `BBG`.** Values come back as strings and every downstream repo
   re-writes the same "parse to floats, pivot to a frame" boilerplate. Add an *additive*
   `hist_batch(..., as_frame=True)` / `.to_frame()` returning a typed pandas DataFrame. Additive
   = zero backward-compat risk. *Why now:* it deletes duplicated glue from ASADO, 13F, Market
   Top. *First step:* one helper that maps the existing list-of-dicts to a DataFrame with numeric
   coercion. *Reuses:* pandas (already in `.venv`).

4. **Offline test harness (this is also the FABLE.md P0 contract).** A `tests/` dir covering the
   pure logic — IP parsing/filtering, `_is_quota` markers, field-exception shapes — with captured
   fixture strings. No live Terminal needed. *Why now:* it's the regression net that lets you (or
   Codex) change this shared file without fear, and it fixes the divergent-IP bug in the same
   stroke. *First step:* run the embedded Divecha contract via the handoff prompt in FABLE.md.
   *Reuses:* the Divecha skill + Codex CLI for the volume typing.

5. **Fold `lessons.md` + `proven-tickers.md` into the personal-knowledge MCP.** The 23 MB
   knowledge base is currently read-by-opening-files. The append-only lessons log and the
   verified ticker maps are exactly what you'd want to *semantic-search* ("what's the verified
   WIRP ticker for Brazil?") from any repo or agent. *Why now:* Bloomberg knowledge is your most
   reused cross-repo asset and the MCP is already wired globally. *First step:* a sync script that
   ingests `references/lessons.md` entries as personal-knowledge insights. *Reuses:*
   personal-knowledge MCP.

6. **Proper packaging (`pyproject.toml` + `pip install -e`).** Replace the `sys.path.insert`
   hack in ~10 repos with `import opusbloomberg`. *Why now / caveat:* real value (kills a fragile
   pattern) but the migration touches every dependent repo, so do it opportunistically when you're
   already in those repos — not as a standalone push. *First step:* add `pyproject.toml` now,
   migrate importers lazily.

## Quick wins (< 1 hour each)

- **Commit the pending working-tree edits.** `bbg.py`, `bloomberg_connect.py`, and three skill
  files have uncommitted changes plus an untracked `references/askb-discovery.md` sitting in the
  tree. On a Dropbox-synced repo that's a corruption/loss risk — commit or stash today.
- **Ship the one-shot CLI** (extension 1) — genuinely doable in under an hour.
- **Fix `ping()` swallowing quota errors** (FABLE.md P1) — a 10-line change so a quota breach
  stops masquerading as "connection down."
- **Cap `outputs/connection_log.txt`** — it's ~800 KB of append-only log and growing.

## What NOT to do

- **Do not add a Bloomberg mock / simulation mode.** It violates your own FAIL-IS-FAIL rule and
  would rot silently. (Sharp distinction: offline unit tests of the *pure parsing/quota logic*
  using real captured `ipconfig`/response strings are **not** a mock and are worth building —
  that's extension 4. Faking Bloomberg *data* is the thing to refuse.)
- **Do not turn this into a long-running daemon/service.** The connection is inherently fragile —
  Terminal logout, VM subnet flips, bbcomm dying on reboot. On-demand setup that fails loudly is
  the correct design; a daemon would just serve stale connections and hide the failure you need
  to see.
- **Do not chase cross-platform / Linux support.** It's macOS + Parallels by nature; abstracting
  that away is effort spent on a portability you'll never use.
