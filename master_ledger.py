"""
=============================================================================
SCRIPT NAME: master_ledger.py
=============================================================================

DESCRIPTION:
    THE GATE. One append-only ledger that sees every Bloomberg request sent
    through bbg.py's `BBG` class, from EVERY project on this machine,
    regardless of whether the calling script logs anything itself.

    WHY THIS EXISTS: as of 2026-08-13 there are 8+ separate quota ledgers
    (Global Data Mart, WSH, ASADO, Economic Surprise Lab, 13F, LifeCycle...),
    each trusting its calling script to self-report `unique_ids_touched`
    honestly. That trust broke twice in one week: a mislogged quarterly
    fundamentals pull inflated one ledger's monthly count by 3,137 phantom
    IDs, and refresh_trading_data.py logged one "new unique ID" per FIELD
    CALL instead of per distinct security (294 logged vs. ~56 real). Neither
    bug was caught until someone went looking -- and a terminal-wide hard
    stop on 2026-08-12/13 could not be traced to any single project's
    self-reported numbers precisely because every number in play was a
    script's CLAIM about what it sent, not a record of what actually went
    out over the wire.

    This module is instrumented into bbg.py's `_send_request` -- the single
    chokepoint every request-building method (`ref`, `hist`, `hist_batch`,
    `hist_batch_multi`, `bds`, `bds_batch`, `intraday_bar`, ...) already
    funnels through. It reads the ACTUAL blpapi Request object being sent --
    the real security list, the real field list -- not a script's summary of
    it. That makes the monthly "touched securities" set ground truth by
    construction: it cannot be wrong the way a self-reported count can be,
    because it never asks the caller to describe its own request.

    Nothing about this changes behavior. It cannot block, slow, or alter a
    request -- any failure inside this module is caught and swallowed so a
    logging bug can never take down a real Bloomberg pull. The circuit
    breaker (`_assert_calls_allowed`, `quota_guard.py`) remains the ONLY
    thing that can stop a request; this module only watches.

INPUT FILES: none read at import time.

OUTPUT FILES:
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/master_bloomberg_log.csv
        one row per request: timestamp, caller (inferred from the call
        stack), request_type, n_securities, n_fields, est_hits
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/touched_securities_<YYYY-MM>.json
        the TRUE set of distinct securities seen this calendar month,
        extracted from the wire, not self-reported

VERSION: 1.0
LAST UPDATED: 2026-08-13
AUTHOR: Claude (for Arjun Divecha)

DEPENDENCIES: Python standard library only (csv, json). blpapi only at the
    call site in bbg.py, never imported here directly -- this module must
    stay importable and testable without a live Bloomberg session.

USAGE:
    # wired automatically into every BBG call via bbg.py's _send_request.
    # Nothing to call directly in normal use.

    # ground-truth status, no Bloomberg call:
    python master_ledger.py status

NOTES:
    - Every write is atomic (temp file + rename for the JSON set; append-only
      for the CSV, which is safe under POSIX for single-writer append).
    - The monthly touched-set resets naturally: a new file per YYYY-MM, no
      migration or explicit reset step needed.
    - Caller inference walks the call stack for the first frame outside this
      file and outside bbg.py, and reports its containing project directory
      name (e.g. "ASADO", "Global Data Mart") -- best-effort, never raises.
=============================================================================
"""

from __future__ import annotations

import csv
import inspect
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

_HERE = Path(__file__).resolve().parent
# OPUSBLOOMBERG_GATE_DIR relocates the ledger together with budget_gate.py's
# files -- tests only. Read at import, so set it before importing.
LOG_DIR = Path(os.environ.get("OPUSBLOOMBERG_GATE_DIR", _HERE)) / "logs"
MASTER_LOG = LOG_DIR / "master_bloomberg_log.csv"
FIELDNAMES = ["timestamp", "caller", "request_type", "n_securities",
              "n_fields", "est_hits", "sample_security"]

_WORKING_ROOT = Path("/Users/arjundivecha/Dropbox/AAA Backup/A Working")
_RESET_TZ = ZoneInfo("America/New_York")  # reset is midnight EASTERN (NY) -- measured from the 2026-09-06 -4001 breach
# terminal's actual reset boundary. UTC would roll the month over ~7-8h early
# every evening; on 2026-08-31 that put an entire evening's requests into a
# "September" touched-set file while the terminal was still in August.


def _touched_file(as_of: Optional[datetime] = None) -> Path:
    dt = as_of or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local = dt.astimezone(_RESET_TZ)
    return LOG_DIR / f"touched_securities_{local:%Y-%m}.json"


_PLUMBING = {"master_ledger.py", "bbg.py", "budget_gate.py", "opus_blpapi_hook.py"}


def _infer_caller() -> str:
    """Best-effort: the first stack frame outside the OpusBloomberg plumbing
    (this file, bbg.py, the budget gate, the blpapi hook) and outside any
    installed package, reported as its containing project directory under
    A Working/ -- or the script's file name when it lives elsewhere."""
    try:
        for frame_info in inspect.stack():
            path = Path(frame_info.filename).resolve()
            if path.name in _PLUMBING or "site-packages" in path.parts \
                    or frame_info.filename.startswith("<"):
                continue
            try:
                rel = path.relative_to(_WORKING_ROOT)
                return str(rel.parts[0]) if rel.parts else path.name
            except ValueError:
                return path.name
    except Exception:  # noqa: BLE001 - never let caller inference break a call
        pass
    return "unknown"


def _as_element(request: Any):
    """blpapi.Request exposes its contents ONLY via asElement().

    Request has no hasElement/getElement of its own -- calling those raises
    AttributeError. The first version of this module assumed otherwise and
    was validated against a hand-written mock that shared the assumption, so
    the mock passed while the real thing silently logged zero securities on
    every request. Always reach the payload through asElement().
    """
    try:
        return request.asElement()
    except Exception:  # noqa: BLE001
        return None


def _extract_securities(request: Any) -> list[str]:
    """Real ticker strings from the wire request, not a script's summary."""
    out: list[str] = []
    el = _as_element(request)
    if el is None:
        return out
    try:
        if el.hasElement("securities"):
            arr = el.getElement("securities")
            for i in range(arr.numValues()):
                out.append(str(arr.getValueAsString(i)))
        elif el.hasElement("security"):
            out.append(str(el.getElementAsString("security")))
    except Exception:  # noqa: BLE001
        pass
    return out


def _extract_field_count(request: Any) -> int:
    el = _as_element(request)
    if el is None:
        return 1
    try:
        if el.hasElement("fields"):
            return int(el.getElement("fields").numValues())
    except Exception:  # noqa: BLE001
        pass
    return 1


def _extract_request_type(request: Any) -> str:
    """Request type from the element name (e.g. 'ReferenceDataRequest').

    blpapi.Request has no messageType() -- that lives on Message, not
    Request. asElement().name() is the correct source.
    """
    el = _as_element(request)
    if el is None:
        return "unknown"
    try:
        return str(el.name())
    except Exception:  # noqa: BLE001
        return "unknown"


def log_request(request: Any, caller: Optional[str] = None,
                securities: Optional[list[str]] = None,
                n_fields: Optional[int] = None) -> None:
    """Called from budget_gate.gated_send, right before the request is sent.
    The gate passes what it already extracted so both see the same request.

    Charge-at-send: this records that a request WENT OUT, not its outcome.
    Never raises -- a bug here must never be able to block a real Bloomberg
    call, so every step is wrapped and failures are silently absorbed.
    """
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        if securities is None:
            securities = _extract_securities(request)
        if n_fields is None:
            n_fields = _extract_field_count(request)
        req_type = _extract_request_type(request) if request is not None else "Subscription"

        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "caller": caller or _infer_caller(),
            "request_type": req_type,
            "n_securities": len(securities),
            "n_fields": n_fields,
            "est_hits": max(len(securities), 1) * max(n_fields, 1),
            "sample_security": securities[0] if securities else "",
        }
        write_header = not MASTER_LOG.exists()
        with MASTER_LOG.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDNAMES)
            if write_header:
                w.writeheader()
            w.writerow(row)

        if securities:
            _update_touched_set(securities)
    except Exception:  # noqa: BLE001 - logging must never break a live call
        pass


def _update_touched_set(new_securities: list[str]) -> None:
    path = _touched_file()
    existing: set = set()
    if path.exists():
        try:
            existing = set(json.loads(path.read_text()))
        except (OSError, json.JSONDecodeError):
            existing = set()
    existing |= set(new_securities)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(sorted(existing), indent=0))
    tmp.replace(path)


def touched_this_month(as_of: Optional[datetime] = None) -> set:
    """The TRUE set of distinct securities seen this month, from the wire."""
    path = _touched_file(as_of)
    if not path.exists():
        return set()
    try:
        return set(json.loads(path.read_text()))
    except (OSError, json.JSONDecodeError):
        return set()


def hits_today_master(as_of: Optional[datetime] = None) -> int:
    """Terminal-wide hits so far in the current EASTERN (NY) day, from the master
    ledger alone -- independent of any project's own accounting."""
    if not MASTER_LOG.exists():
        return 0
    import pandas as pd  # local import: keep the module importable without pandas
    d = pd.read_csv(MASTER_LOG)
    ts = pd.to_datetime(d["timestamp"], format="ISO8601", utc=True)
    local = ts.dt.tz_convert("America/New_York")
    now = as_of or datetime.now(timezone.utc)
    # pd.Timestamp refuses tz= alongside an already-tz-aware datetime; convert
    # rather than construct, so this works for both aware and naive inputs.
    now_ts = pd.Timestamp(now)
    if now_ts.tzinfo is None:
        now_ts = now_ts.tz_localize("UTC")
    today = now_ts.tz_convert("America/New_York").strftime("%Y-%m-%d")
    return int(d.loc[local.dt.strftime("%Y-%m-%d") == today, "est_hits"].sum())


def _status() -> None:
    n_today = hits_today_master()
    touched = touched_this_month()
    print(f"[master_ledger] today (Eastern, NY): {n_today:,} hits, terminal-wide, "
          f"from the wire")
    print(f"[master_ledger] this month: {len(touched):,} distinct securities "
          f"touched, from the wire (ground truth, not self-reported)")
    if MASTER_LOG.exists():
        import pandas as pd
        d = pd.read_csv(MASTER_LOG)
        by_caller = d.groupby("caller")["est_hits"].sum().sort_values(ascending=False)
        print("\nby caller (all-time in this log):")
        for caller, hits in by_caller.items():
            print(f"  {caller:<28} {hits:>10,.0f}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        _status()
    else:
        print("usage: python master_ledger.py status")
