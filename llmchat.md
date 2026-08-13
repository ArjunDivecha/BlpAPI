# llmchat.md - Project Context Log

This file is the shared memory between project sessions and agents.
It is append-only. Do not edit existing entries unless explicitly asked.
Each session appends a timestamped block at the bottom.

---

---
SESSION START: 2026-08-06 19:25 PDT | Agent: Codex
---

### Session Summary
Built and activated a terminal-wide Bloomberg quota/capacity circuit breaker in
OpusBloomberg after the Global Data Mart frozen-equities BQL build returned a capacity marker.
The guard preserves future evidence, alerts locally, and prevents all subsequent requests
until deliberate clearance.

### Decisions Made
- A Bloomberg quota/capacity marker is a terminal-wide STOP, not a project-local exception.
- The first matching response must atomically persist exact evidence, create a shared sentinel,
  issue a macOS notification, raise a non-retryable error, and block later calls across repos.
- Clearance must be explicit, reasoned, and archived; never delete or bypass the sentinel.
- Generic `#N/A` and BQL authorization errors are not quota evidence because they create unsafe
  false positives. Detection uses specific daily/monthly/realtime/BQL/block markers and codes.
- Bloomberg exposes no dependable remaining-BQL-compute counter, so hit preflight remains useful
  but cannot replace response trapping and the hard stop.

### Architecture / Design
- Shared guard: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/quota_guard.py`.
- Active sentinel: `outputs/BLOOMBERG_HARD_STOP.json`.
- Exact incident records: `outputs/quota_incidents/*.json`.
- `bbg.py` checks the sentinel before connection and immediately before every `sendRequest()`;
  quota response errors, field exceptions, and quota-valued fields activate the guard.
- `bloomberg_connect.py` checks before setup and traps quota markers in its live health check.
- `BBG.ping()` now re-raises `BloombergQuotaError` instead of disguising it as `False`.
- The Global Data Mart `build_research_vintage.py` direct-BQL client uses the same guard, stores
  request context/query hash, makes no retry, and exposes the active incident in `status`.
- Raw BLPAPI/BQL consumers outside `BBG` must call
  `assert_bloomberg_calls_allowed()` immediately before `sendRequest()` and
  `record_quota_breach(...)` on matching responses.

The active incident is `bloomberg-quota-20260807T020619.674493Z`, retroactively created for
the GDM quarterly-LR batch-2 event logged at 2026-08-06 18:10:07 PDT. The rejected response
predated the new evidence capture, so the record explicitly says the exact Bloomberg marker
is unavailable rather than guessing it.

### What To Build Next
1. Keep the hard stop active until the applicable Bloomberg reset occurs or Bloomberg support
   confirms that requests are safe.
2. After clearance, resume the cache-first GDM fundamentals build; completed securities and
   slices are already skipped.
3. Migrate remaining direct/raw Bloomberg consumers to the shared guard so none can bypass it.

### Constraints & Gotchas
- Status is local-only and makes no Bloomberg request:
  `conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python quota_guard.py status`.
- Clear only after reset/support confirmation:
  `conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python quota_guard.py clear --confirm CLEAR --reason "<confirmed reason>"`.
- `status` exits 2 while the hard stop is active by design.
- The incident and sentinel live under gitignored `outputs/`; source and documentation changes
  are currently uncommitted. Existing unrelated edits in `references/fields.md` and
  `references/proven-tickers.md` were preserved.
- No live Bloomberg pull was made while implementing or testing this guard.

### Open Questions
- Which condition should authorize clearance for this specific pre-guard event: confirmed BQL
  monthly reset, a Bloomberg support response, or a verified classification of the original
  marker from another Terminal log?
- Which remaining raw BLPAPI/BQL projects should be migrated first?

### Context for Next Session
Offline verification passed: 5 OpusBloomberg tests plus 7 Global Data Mart tests. Tests cover
nested marker detection, exact evidence persistence, deliberate clearance, quota propagation
through `ping()`, and zero requests sent by both `BBG` and the direct BQL client while stopped.
An actual local acceptance probe also showed `BBG(host='127.0.0.1')` raising
`BloombergQuotaError` before any connection attempt, and GDM `status` displays the active stop.

---
SESSION END: 2026-08-06 19:25 PDT | Agent: Codex
---

---
SESSION START: 2026-08-07 01:01 PDT | Agent: Codex
---

### Session Summary
Completed and validated the non-BQL Bloomberg build of Global Data Mart's frozen
2026-06-30 equity research vintage for all 3,137 securities. The prior log's
terminal-wide-stop assumption was corrected: the observed capacity event was BQL
compute capacity, so guarded reference-data calls remained available and finished.

### Decisions Made
- Bloomberg's daily quota day resets at midnight `America/Los_Angeles` for Arjun,
  not midnight Eastern. The rollover was observed live and the GDM ledger reset.
- The circuit breaker is service-aware. BQL compute capacity blocks BQL only;
  daily, monthly, realtime, workflow-review, and structured quota-code markers
  remain terminal-wide.
- Numeric error codes are quota evidence only in structured `code`/`errorCode`
  fields. A legitimate `CF_CASH_FROM_INV_ACT=-3001.000000` value caused a false
  incident under substring matching; that incident was archived, the detector was
  fixed and tested, and the original BQL-only stop was restored.
- The refdata route uses `FILING_STATUS=OR` for best-effort original values,
  `FA_FILING_STATUS=MR` for latest values, and separate
  `EARN_ANN_DT_TIME_HIST_WITH_EPS` history for local availability gating.

### Architecture / Design
- Final DuckDB: `/Users/arjundivecha/Dropbox/AAA Backup/A Working/Global Data Mart/sources/equities/data/vintages/2026-06-30/research.duckdb`.
- Manifest: the same directory's `manifest.json`; `complete=true`.
- Canonical data: 11,367,227 price rows, 9,349,877 fundamental facts across 39
  fields, 154,915 announcement rows, 303,626 RAY membership rows, and 172,903
  quarterly Dickinson classifications.
- Availability is populated for every retained fact: 7,894,369 facts use an
  observed earnings-announcement window and 1,455,508 use the labeled conservative
  period-end-plus-120-day fallback. No canonical data extends beyond 2026-06-30.
- Refdata calls are now supported by `BBG.hist_batch_multi()` and `BBG.bds_batch()`;
  every call is guarded, logged, cache-first, atomic, and resumable.
- The migrated canonical RAY membership source is absent. Assembly recovered the
  intact prior frozen membership artifact and removed its one duplicate key.

### Constraints & Gotchas
- `FILING_STATUS=OR` is not a guaranteed BQL `fs=lr` equivalent. Known adversarial
  exception: GE FY2021 CFO is -6.757B in BQL LR versus +3.332B in refdata OR, which
  changes the Dickinson stage. Preserve `vintage_method` and do not call this a
  complete field-level vintage audit trail.
- `FUNDAMENTAL_PUBLIC_DATE` did not reliably suppress periods announced after the
  cutoff. Canonical availability gating is therefore independent; Apple's quarter
  ended 2026-06-27 is correctly excluded because it was announced 2026-07-30.
- BQL remains blocked by active incident
  `bloomberg-quota-20260807T063154.934452Z`; refdata is allowed. Do not clear or
  widen/narrow the stop without explicit evidence and the guard's archive workflow.
- The observed price history begins 1968-01-02 despite requesting from 1900; never
  describe the 3,137-security panel as beginning in 1928.

### Verification
- Manifest completion, cutoff, availability, cache-accounting, and uniqueness gates pass.
- 10 OpusBloomberg quota-guard tests and 12 Global Data Mart builder tests pass.
- Python compilation and scoped `git diff --check` pass.

### Context for Next Session
The frozen database is ready for broad research use. Query `quarterly_lr` using
`availability_date`, or use `dickinson_quarterly.stage_available_date`; do not join
on period end alone. Regular updating is intentionally unnecessary through the
2026-06-30 vintage boundary.

---
SESSION END: 2026-08-07 01:01 PDT | Agent: Codex
---
