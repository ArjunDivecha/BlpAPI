"""
=============================================================================
SCRIPT NAME: budget_gate.py
=============================================================================

DESCRIPTION:
    THE BUDGET GATE. Refuses a Bloomberg request BEFORE it goes over the wire
    when it would spend quota nobody approved. master_ledger.py only watches;
    this module can say no.

    WHY THIS EXISTS: on 2026-09-11 a one-off option-overlay experiment
    (A Complete/T2 Factor Timing Fuzzy/Experiments Deep Dive/
    exp_overlay_fetch_bbg.py) priced every strike on 34 ETF option chains and
    added 2,602 option contracts to September's unique-security count in a
    few minutes, taking the month from 5,007 to 7,610. It went through bbg.py
    and was logged perfectly -- and nothing stopped it. Bloomberg raised a
    -4002 "Workflow review needed" three days later and the terminal has been
    blocked since. Logging after the fact is not a budget.

    Every request is checked, under an exclusive file lock (so concurrent
    processes cannot both spend the last of the headroom), against:

      1. The hard stop (quota_guard.py) -- unchanged, checked first.
      2. The DAILY HIT CEILING (Eastern day, from the master ledger).
      3. The MONTHLY CEILING on distinct securities touched this month.
         Securities already touched this month are free and always pass.
      4. The per-caller FREE ALLOWANCE of new names per month. New names that
         are RECURRING (touched in each of the two previous months, or listed
         in recurring_extra.json) do not use the allowance -- that is what
         lets ASADO's daily 400-odd names through on the 1st of each month.
         Anything else beyond the allowance needs an APPROVAL file.

      5. OPTIONS -- a much harder gate (added 2026-09-22). Every option
         contract is its own security to Bloomberg, so one chain across
         strikes and expiries is hundreds of new names. New option contracts
         get NO free allowance, are never "recurring", and are not covered by
         ordinary approvals. They need an OPTIONS approval
         (`approve-options`, confirm phrase "APPROVE OPTIONS") naming the
         caller, month and maximum number of contracts, and the month's
         total of option contracts may not pass options_monthly_ceiling
         unless that approval says override_ceiling. BQL queries that touch
         options (options(...), opt_* fields, chain fields) carry no
         security list, so they are refused unless the caller holds an
         options approval that explicitly allows BQL. Listing a chain with
         bds(underlying, "OPT_CHAIN") is one security and passes as normal --
         pick the few strikes you need from it, then ask for an approval.

    Approvals are JSON files in approvals/ that Arjun creates with
    `budget_gate.py approve`. An approval names a caller, a month and a
    maximum number of new names. It still respects the monthly ceiling unless
    it explicitly says override_ceiling.

    Refusal raises BloombergBudgetRefused. bbg.py re-raises it as
    BloombergBudgetError (a BloombergQuotaError subclass) so every existing
    "stop, never retry" handler already does the right thing. A refusal is
    NOT a Bloomberg breach: it does not trip the hard stop, and its message
    deliberately contains none of quota_guard's breach markers.

    The gate is entered from two places: bbg.py's BBG._send_request, and
    opus_blpapi_hook.py, which patches blpapi.Session itself for scripts that
    import blpapi directly. A thread-local flag stops the two from charging
    the same request twice.

INPUT FILES:
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/budget_config.json
        ceilings and allowances (committed)
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/approvals/*.json
        Arjun's approvals for spend beyond the free allowance (committed)
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/recurring_extra.json
        optional hand-kept list of securities treated as recurring
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/touched_securities_<YYYY-MM>.json
        this month's and the two previous months' touched sets (master_ledger)
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/master_bloomberg_log.csv
        read for today's hit count

OUTPUT FILES:
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/gate_usage_<YYYY-MM>.json
        new names charged per caller (free allowance) and per approval
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/logs/budget_refusals.csv
        one row per refused request
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/approvals/<id>.json
        written only by the `approve` subcommand
    (plus the master ledger files, via master_ledger.log_request)

    Set OPUSBLOOMBERG_GATE_DIR to relocate config, approvals and logs (tests only).

VERSION: 1.1 (options gate)
LAST UPDATED: 2026-09-22
AUTHOR: Claude (for Arjun Divecha)

DEPENDENCIES: Python standard library only. Never imports blpapi.

USAGE:
    python budget_gate.py status
    python budget_gate.py estimate --caller "Global Data Mart" --securities-file names.txt
    python budget_gate.py approve --caller "Global Data Mart" --month 2026-10 \\
        --names 2725 --reason "pre-2010 purchase" --confirm APPROVE
    python budget_gate.py approve-options --caller "T2 Factor Timing" --month 2026-10 \\
        --contracts 40 --reason "ATM QQQ calls, 2 expiries" --confirm "APPROVE OPTIONS"

NOTES:
    - There is deliberately no environment variable or flag that turns the
      gate off. Spending beyond the allowance goes through an approval file.
    - The unit is plain distinct securities. Bloomberg may meter
      (security x field category); if so every figure here is a floor, which
      is why the ceiling sits below Bloomberg's own 4,000-5,000 guidance.
    - BQL requests carry no security list and pass uncounted (BQL is thought
      to be compute-metered, not unique-metered) -- EXCEPT BQL that reaches
      options, which needs an options approval with allow_bql.
    - Options are detected by ticker shape (dated strike tickers, OCC codes,
      futures-option codes). A contract addressed only by /bbgid/ or /buid/
      is not recognised as an option and falls under the ordinary rules.
    - Excel BDP/BDH on the Windows side cannot be seen or gated from here.
=============================================================================
"""

from __future__ import annotations

import argparse
import csv
import fcntl
import json
import os
import re
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Optional
from zoneinfo import ZoneInfo

import master_ledger
import quota_guard

_HERE = Path(__file__).resolve().parent
RESET_TZ = ZoneInfo("America/New_York")

DEFAULT_CONFIG = {
    "monthly_ceiling": 3800,
    "daily_hit_ceiling": 450000,
    "free_new_per_caller_month": 150,
    "options_monthly_ceiling": 100,
}

# Bloomberg option-contract tickers. Each contract is a separate security to
# the monthly meter, so these are what the options gate counts.
_OPTION_TICKER = [
    # QQQ US 10/16/26 C450 Equity, SPXW US 12/19/25 P4000 Index
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\s+[CP]\s?\d+(?:\.\d+)?\b", re.I),
    # OCC symbology: AAPL  250117C00150000
    re.compile(r"\b\d{6}[CP]\d{8}\b", re.I),
    # futures options: ESZ5C 5000 Index, CLF6P 60 Comdty
    re.compile(r"^\s*[A-Z0-9]{1,5}[FGHJKMNQUVXZ]\d{1,2}[CP]\s+\d+(?:\.\d+)?\s+"
               r"(?:Index|Comdty|Curncy)\b", re.I),
]
# BQL expressions that reach option contracts.
_OPTION_BQL = re.compile(r"\boptions\s*\(|\bopt_\w+|\bchain_\w+|\boption_\w+", re.I)


def is_option(security: str) -> bool:
    return any(p.search(security) for p in _OPTION_TICKER)


def bql_touches_options(expression: Optional[str]) -> bool:
    return bool(expression) and bool(_OPTION_BQL.search(expression))


class BloombergBudgetRefused(RuntimeError):
    """The budget gate refused a request before it was sent. Stop; do not retry."""


# ----------------------------------------------------------------------------
# paths (all relocatable together for tests)
# ----------------------------------------------------------------------------

def _root() -> Path:
    override = os.environ.get("OPUSBLOOMBERG_GATE_DIR")
    return Path(override) if override else _HERE


def _logs() -> Path:
    return _root() / "logs"


def config_path() -> Path:
    return _root() / "budget_config.json"


def approvals_dir() -> Path:
    return _root() / "approvals"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def month_key(as_of: Optional[datetime] = None) -> str:
    return (as_of or _now()).astimezone(RESET_TZ).strftime("%Y-%m")


def _shift_month(key: str, back: int) -> str:
    y, m = map(int, key.split("-"))
    idx = y * 12 + (m - 1) - back
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


# ----------------------------------------------------------------------------
# small JSON helpers
# ----------------------------------------------------------------------------

def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        # Fail closed: a corrupt budget file must not become free spend.
        raise BloombergBudgetRefused(
            f"Budget gate cannot read {path} ({exc}); refusing until it is repaired."
        ) from exc


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(_read_json(config_path(), {}))
    return cfg


def _touched(key: str) -> set:
    return set(_read_json(_logs() / f"touched_securities_{key}.json", []))


def recurring_set(key: str) -> set:
    """Names touched in BOTH of the two previous months, plus the hand list."""
    prev1, prev2 = _touched(_shift_month(key, 1)), _touched(_shift_month(key, 2))
    extra = set(_read_json(_root() / "recurring_extra.json", []))
    return (prev1 & prev2) | extra


def _usage_path(key: str) -> Path:
    return _logs() / f"gate_usage_{key}.json"


def load_usage(key: str) -> dict:
    usage = _read_json(_usage_path(key), {})
    usage.setdefault("free", {})
    usage.setdefault("approvals", {})
    usage.setdefault("options_approvals", {})
    return usage


def load_approvals(key: str, kind: str = "names") -> list[dict]:
    """Approvals for the month. kind "names" (ordinary) or "options"."""
    out = []
    d = approvals_dir()
    if not d.exists():
        return out
    for path in sorted(d.glob("*.json")):
        a = _read_json(path, {})
        if (a.get("month") == key and not a.get("revoked")
                and a.get("kind", "names") == kind):
            a["id"] = path.stem
            out.append(a)
    return out


# ----------------------------------------------------------------------------
# daily hits: cached reload of the master ledger, plus this process's own adds
# ----------------------------------------------------------------------------

_hits_cache = {"day": None, "base": 0, "loaded_at": 0.0, "since": 0}


def _day_key(as_of: Optional[datetime] = None) -> str:
    return (as_of or _now()).astimezone(RESET_TZ).strftime("%Y-%m-%d")


def hits_today() -> int:
    day = _day_key()
    c = _hits_cache
    if c["day"] != day or time.monotonic() - c["loaded_at"] > 30:
        total = 0
        log = master_ledger.MASTER_LOG
        if log.exists():
            with log.open(newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    try:
                        ts = datetime.fromisoformat(row["timestamp"])
                        if _day_key(ts) == day:
                            total += int(row.get("est_hits") or 0)
                    except (ValueError, TypeError, KeyError):
                        continue
        c.update(day=day, base=total, loaded_at=time.monotonic(), since=0)
    return c["base"] + c["since"]


# ----------------------------------------------------------------------------
# the gate
# ----------------------------------------------------------------------------

_tls = threading.local()


def in_gate() -> bool:
    return bool(getattr(_tls, "active", False))


@contextmanager
def _file_lock():
    _logs().mkdir(parents=True, exist_ok=True)
    with open(_logs() / ".budget_gate.lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _record_refusal(caller: str, reason: str, n_secs: int, n_new: int, sample: str) -> None:
    try:
        path = _logs() / "budget_refusals.csv"
        header = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if header:
                w.writerow(["timestamp", "caller", "n_securities", "n_new", "sample", "reason"])
            w.writerow([_now().isoformat(timespec="seconds"), caller, n_secs, n_new, sample, reason])
    except OSError:
        pass


def _refuse(caller: str, reason: str, secs: list[str], new: list[str],
            approve_cmd: str = "approve") -> None:
    sample = ", ".join(new[:3]) if new else (secs[0] if secs else "")
    _record_refusal(caller, reason, len(secs), len(new), sample)
    raise BloombergBudgetRefused(
        f"OpusBloomberg budget gate refused this request from '{caller}' before "
        f"sending: {reason} Request: {len(secs)} securities, {len(new)} not yet "
        f"touched this month (e.g. {sample}). Nothing was sent. Do not retry; "
        f"shrink the request, or ask Arjun for an approval "
        f"(python budget_gate.py {approve_cmd} ...). Status: python budget_gate.py status"
    )


def _options_approval(caller: str, key: str, usage: dict, n: int,
                      bql: bool = False, override: bool = False) -> Optional[dict]:
    for a in load_approvals(key, kind="options"):
        if a.get("caller") != caller or (bql and not a.get("allow_bql")):
            continue
        if override and not a.get("override_ceiling"):
            continue
        left = int(a["max_contracts"]) - usage["options_approvals"].get(a["id"], 0)
        if left >= n:
            return a
    return None


def decide(caller: str, securities: list[str], n_fields: int,
           as_of: Optional[datetime] = None,
           bql_expression: Optional[str] = None) -> dict:
    """Pure decision (no side effects): returns a plan or raises BloombergBudgetRefused."""
    cfg = load_config()
    key = month_key(as_of)
    uniq = list(dict.fromkeys(securities))
    touched = _touched(key)
    new = [s for s in uniq if s not in touched]
    est_hits = max(len(securities), 1) * max(n_fields, 1)

    if hits_today() + est_hits > cfg["daily_hit_ceiling"]:
        _refuse(caller, f"today's hits would pass the daily ceiling of "
                        f"{cfg['daily_hit_ceiling']:,} (already {hits_today():,}).",
                securities, new)
    plan = {"month": key, "new": new, "free": 0, "approval": None, "est_hits": est_hits,
            "options_new": 0, "options_approval": None}

    # Options gate, BQL side: the query names no contracts, so it cannot be
    # counted -- it needs an options approval that explicitly allows BQL.
    if bql_touches_options(bql_expression):
        a = _options_approval(caller, key, load_usage(key), 0, bql=True)
        if a is None:
            _refuse(caller, "this BQL query reaches option contracts (options(...), "
                            "opt_*/chain fields). Every contract is a separate security "
                            "to Bloomberg and a BQL chain can resolve hundreds of them "
                            "uncounted. It needs an options approval with --bql.",
                    securities, new, "approve-options")
        plan["options_approval"] = a["id"]
    if not new:
        return plan

    # Options gate, contract side: no allowance, never recurring, own approvals.
    opt_new = [s for s in new if is_option(s)]
    if opt_new:
        usage = load_usage(key)
        a = _options_approval(caller, key, usage, len(opt_new))
        if a is None:
            _refuse(caller, f"it would add {len(opt_new)} new option contracts. Each "
                            f"strike and expiry is a separate security to Bloomberg, so "
                            f"option pulls get no free allowance and need an options "
                            f"approval.", securities, opt_new, "approve-options")
        opt_after = sum(1 for s in touched if is_option(s)) + len(opt_new)
        if opt_after > cfg["options_monthly_ceiling"]:
            a = _options_approval(caller, key, usage, len(opt_new), override=True)
        if a is None:
            _refuse(caller, f"the month would reach {opt_after:,} option contracts, over "
                            f"the options ceiling of {cfg['options_monthly_ceiling']:,}; passing "
                            f"it needs an options approval with --override-ceiling.",
                    securities, opt_new, "approve-options")
        plan["options_new"] = len(opt_new)
        plan["options_approval"] = a["id"]

    recurring = recurring_set(key)
    needs_allowance = [s for s in new if s not in recurring and not is_option(s)]
    usage = load_usage(key)
    free_left = cfg["free_new_per_caller_month"] - usage["free"].get(caller, 0)

    approval = None
    if needs_allowance and len(needs_allowance) > free_left:
        for a in load_approvals(key):
            if a.get("caller") != caller:
                continue
            left = int(a["max_new_names"]) - usage["approvals"].get(a["id"], 0)
            if left >= len(needs_allowance):
                approval = a
                break
        if approval is None:
            _refuse(caller, f"it would add {len(needs_allowance)} new non-recurring "
                            f"names and '{caller}' has {max(free_left, 0)} of its "
                            f"{cfg['free_new_per_caller_month']} free new names left "
                            f"for {key}, with no approval covering the rest.",
                    securities, new)

    after = len(touched) + len(new)
    if after > cfg["monthly_ceiling"] and not (approval and approval.get("override_ceiling")):
        _refuse(caller, f"the month would reach {after:,} distinct securities, over "
                        f"the monthly ceiling of {cfg['monthly_ceiling']:,} "
                        f"(already {len(touched):,}).", securities, new)

    if approval:
        plan["approval"] = approval["id"]
    else:
        plan["free"] = len(needs_allowance)
    return plan


def _bql_expression(request: Any) -> Optional[str]:
    el = master_ledger._as_element(request)
    try:
        if el is not None and el.hasElement("expression"):
            return str(el.getElementAsString("expression"))
    except Exception:  # noqa: BLE001
        pass
    return None


def gated_send(request: Any, send: Callable[[], Any], *, caller: Optional[str] = None,
               securities: Optional[list[str]] = None, n_fields: Optional[int] = None) -> Any:
    """Check the hard stop and the budget, charge the ledger, then send.

    `securities`/`n_fields` override extraction from `request` (used for
    subscriptions, whose topics are not in a Request element).
    """
    if in_gate():
        return send()
    # BQL requests (//blp/bqlsvc "sendQuery") answer to a BQL-scoped stop as
    # well as a terminal-wide one; everything else is treated as refdata.
    is_bql = request is not None and master_ledger._extract_request_type(request) == "sendQuery"
    quota_guard.assert_bloomberg_calls_allowed("bql" if is_bql else "refdata")
    caller = caller or master_ledger._infer_caller()
    if securities is None:
        securities = master_ledger._extract_securities(request)
    if n_fields is None:
        n_fields = master_ledger._extract_field_count(request)
    expression = _bql_expression(request) if is_bql else None

    with _file_lock():
        plan = decide(caller, securities, n_fields, bql_expression=expression)
        if plan["new"]:
            key = plan["month"]
            usage = load_usage(key)
            if plan["options_new"]:
                oid = plan["options_approval"]
                usage["options_approvals"][oid] = (
                    usage["options_approvals"].get(oid, 0) + plan["options_new"])
            if plan["approval"]:
                usage["approvals"][plan["approval"]] = (
                    usage["approvals"].get(plan["approval"], 0) + len(plan["new"]))
            elif plan["free"]:
                usage["free"][caller] = usage["free"].get(caller, 0) + plan["free"]
            _write_json(_usage_path(key), usage)
        master_ledger.log_request(request, caller=caller, securities=securities,
                                  n_fields=n_fields)
        _hits_cache["since"] += plan["est_hits"]

    _tls.active = True
    try:
        return send()
    finally:
        _tls.active = False


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def _status() -> None:
    cfg = load_config()
    key = month_key()
    touched = _touched(key)
    usage = load_usage(key)
    print(f"[budget_gate] month {key} (Eastern): {len(touched):,} distinct securities "
          f"touched; ceiling {cfg['monthly_ceiling']:,}; "
          f"headroom {max(cfg['monthly_ceiling'] - len(touched), 0):,}")
    print(f"[budget_gate] today: {hits_today():,} hits; daily ceiling {cfg['daily_hit_ceiling']:,}")
    print(f"[budget_gate] recurring names (free of allowance): {len(recurring_set(key)):,}")
    n_opt = sum(1 for s in touched if is_option(s))
    print(f"[budget_gate] option contracts this month: {n_opt:,}; options ceiling "
          f"{cfg['options_monthly_ceiling']:,}; no free allowance for options")
    for a in load_approvals(key, kind="options"):
        used = usage["options_approvals"].get(a["id"], 0)
        print(f"    options {a['id']}: {a['caller']} {used:,}/{a['max_contracts']:,} "
              f"bql={bool(a.get('allow_bql'))} override_ceiling={bool(a.get('override_ceiling'))}"
              f" -- {a.get('reason', '')}")
    print(f"[budget_gate] free allowance per caller: {cfg['free_new_per_caller_month']}")
    for c, n in sorted(usage["free"].items()):
        print(f"    {c:<32} {n:>6} used")
    appr = load_approvals(key)
    print(f"[budget_gate] approvals for {key}: {len(appr)}")
    for a in appr:
        used = usage["approvals"].get(a["id"], 0)
        print(f"    {a['id']}: {a['caller']} {used:,}/{a['max_new_names']:,} "
              f"override_ceiling={bool(a.get('override_ceiling'))} -- {a.get('reason', '')}")
    stop = quota_guard.read_hard_stop()
    if stop and stop.get("active", True):
        print(f"[budget_gate] HARD STOP ACTIVE since {stop.get('activated_at_utc')} "
              f"({stop.get('operation')}); every call is refused.")


def _estimate(caller: str, path: str, n_fields: int) -> int:
    secs = [ln.strip() for ln in Path(path).read_text().splitlines() if ln.strip()]
    try:
        plan = decide(caller, secs, n_fields)
    except BloombergBudgetRefused as exc:
        print(f"WOULD BE REFUSED: {exc}")
        return 1
    print(f"would pass: {len(secs)} securities, {len(plan['new'])} new this month "
          f"({plan['options_new']} option contracts, approval={plan['options_approval']}), "
          f"{plan['free']} charged to free allowance, approval={plan['approval']}, "
          f"~{plan['est_hits']:,} hits")
    return 0


def _approve(args) -> int:
    if args.confirm != "APPROVE":
        print("Refusing: approvals are Arjun's decision; pass --confirm APPROVE.")
        return 2
    if not re.fullmatch(r"\d{4}-\d{2}", args.month):
        print("--month must be YYYY-MM")
        return 2
    stamp = _now().strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", args.caller).strip("-").lower()
    path = approvals_dir() / f"{args.month}_{slug}_{stamp}.json"
    _write_json(path, {
        "month": args.month, "caller": args.caller, "max_new_names": args.names,
        "override_ceiling": bool(args.override_ceiling), "reason": args.reason,
        "approved_by": "Arjun", "approved_at_utc": _now().isoformat(timespec="seconds"),
    })
    print(f"approval written: {path}")
    return 0


def _approve_options(args) -> int:
    if args.confirm != "APPROVE OPTIONS":
        print('Refusing: option approvals are Arjun\'s decision; pass --confirm "APPROVE OPTIONS".')
        return 2
    if not re.fullmatch(r"\d{4}-\d{2}", args.month):
        print("--month must be YYYY-MM")
        return 2
    stamp = _now().strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", args.caller).strip("-").lower()
    path = approvals_dir() / f"{args.month}_options_{slug}_{stamp}.json"
    _write_json(path, {
        "kind": "options", "month": args.month, "caller": args.caller,
        "max_contracts": args.contracts, "allow_bql": bool(args.bql),
        "override_ceiling": bool(args.override_ceiling), "reason": args.reason,
        "approved_by": "Arjun", "approved_at_utc": _now().isoformat(timespec="seconds"),
    })
    print(f"options approval written: {path}")
    return 0


def main(argv: Optional[Iterable[str]] = None) -> int:
    p = argparse.ArgumentParser(description="OpusBloomberg budget gate")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    e = sub.add_parser("estimate")
    e.add_argument("--caller", required=True)
    e.add_argument("--securities-file", required=True)
    e.add_argument("--fields", type=int, default=1)
    a = sub.add_parser("approve")
    a.add_argument("--caller", required=True)
    a.add_argument("--month", required=True)
    a.add_argument("--names", type=int, required=True)
    a.add_argument("--reason", required=True)
    a.add_argument("--override-ceiling", action="store_true")
    a.add_argument("--confirm", default="")
    o = sub.add_parser("approve-options")
    o.add_argument("--caller", required=True)
    o.add_argument("--month", required=True)
    o.add_argument("--contracts", type=int, required=True)
    o.add_argument("--reason", required=True)
    o.add_argument("--bql", action="store_true", help="also allow BQL options queries")
    o.add_argument("--override-ceiling", action="store_true")
    o.add_argument("--confirm", default="")
    args = p.parse_args(list(argv) if argv is not None else None)
    if args.cmd == "status":
        _status()
        return 0
    if args.cmd == "estimate":
        return _estimate(args.caller, args.securities_file, args.fields)
    if args.cmd == "approve-options":
        return _approve_options(args)
    return _approve(args)


if __name__ == "__main__":
    sys.exit(main())
