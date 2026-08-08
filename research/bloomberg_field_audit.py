"""
=============================================================================
SCRIPT NAME: bloomberg_field_audit.py
=============================================================================

WHAT THIS DOES (for someone with no context)
--------------------------------------------
Arjun's Bloomberg field dictionary — 57,126 unique field mnemonics with
descriptions, datatypes, categories and per-field override lists — was built on
2026-06-12 by `bloomberg_harvest.py`, which swept //blp/apiflds with
CategorizedFieldSearchRequest across 88 hand-written search terms ("price",
"yield", "ebitda", ...). That means the catalog contains only fields that
matched one of those 88 terms. It is a large sample; it has never been shown to
be the complete field universe. Bloomberg's own public estimate ("24,000+
fields") is less than half our count, so the true denominator is unknown.

This script settles it, WITHOUT rebuilding the catalog:

  Stage A — one FieldListRequest per field type ("All", or Static + RealTime as
            a fallback if the schema rejects "All"). This enumerates every field
            ID the seat can see, with no search term involved.
  Stage B — diff those IDs against the existing catalog's field_id set.
  Stage C — FieldInfoRequest, in chunks, for the missing IDs ONLY, to backfill
            mnemonic / description / datatype / category / overrides.
  Stage D — (only with --merge) write a NEW catalog file that is the existing
            catalog plus the gap rows, with override IDs self-resolved to
            mnemonics. The archived catalog is never overwritten.

Why not just rebuild from FieldListRequest? The flat field list is not known to
carry the per-field `overrides` column, and that column is the catalog's most
valuable part (it tells you which override mnemonics a field accepts without
spending a call to find out). Audit and backfill; do not replace.

QUOTA COST
----------
ZERO data-quota hits, expected. //blp/apiflds is a metadata service: no
security is named in any request and no market data value is returned, so
nothing counts against the ~500,000 daily hits cap or the monthly unique-
securities cap. Empirical precedent: the 2026-06-12 harvest ran ~88 apiflds
requests plus //blp/instruments sweeps and was recorded as costing zero data
quota (references/lessons.md, "API-native research pass #2"). This script makes
far fewer requests than that harvest did.

That is an inference from the service's nature plus one prior observation, not
a Bloomberg-documented guarantee. The script therefore fails closed: it honours
the quota_guard hard stop before every request and records a breach incident if
any response text looks like a quota error.

INPUT FILES:
- /Users/arjundivecha/.claude/skills/bloomberg-skill/references/external/bloomberg_field_catalog.parquet
    Baseline catalog to diff against (227,646 field x category rows,
    57,126 unique field_id). Override with --baseline.

OUTPUT FILES (all inside a timestamped run directory, written INCREMENTALLY
with atomic tmp-then-rename, resumable via --resume):
  RUN_DIR = /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/field_audit_<YYYYMMDD_HHMMSS>/
- <RUN_DIR>/field_list_enumeration.parquet
    Every field ID returned by FieldListRequest (field_id, mnemonic,
    description, datatype, field_type_requested). The census.
- <RUN_DIR>/field_catalog_gaps.parquet
- <RUN_DIR>/field_catalog_gaps.xlsx
    Fields present in the enumeration but ABSENT from the baseline catalog,
    with metadata backfilled by FieldInfoRequest. The answer to "what did the
    88-searchSpec harvest miss?"
- <RUN_DIR>/field_catalog_v2.parquet        (only with --merge)
    Baseline catalog + gap rows, override IDs resolved to mnemonics. A NEW
    file; the archived catalog is left untouched.
- <RUN_DIR>/audit_summary.json
    Counts, coverage percentage, field types used, timings, errors.
- <RUN_DIR>/progress.json
    Resume state (which stages and which FieldInfo chunks are done).
- <RUN_DIR>/run.log
    Full console log.

VERSION: 1.0
LAST UPDATED: 2026-08-08
AUTHOR: Claude (for Arjun Divecha)

DEPENDENCIES:
- blpapi, pandas, pyarrow, openpyxl — all in the OpusBloomberg .venv
- quota_guard.py, bbg.py from /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg

USAGE:
  # dry run — no Bloomberg contact, prints the plan and the baseline stats
  conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
      python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/research/bloomberg_field_audit.py" --dry-run

  # the real audit (needs the Terminal logged in on the Parallels VM)
  conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
      python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/research/bloomberg_field_audit.py"

  # resume an interrupted run, and merge the gaps into a v2 catalog
  ... bloomberg_field_audit.py --resume <RUN_DIR> --merge

NOTES:
- Bloomberg Terminal must be open and logged in on the Windows 11 Parallels VM.
- FAIL IS FAIL: a timeout mid-enumeration raises rather than presenting a
  truncated census as complete. Records from fieldTypes that already finished
  are saved; a request that was in flight is simply re-sent on --resume (stage A
  is 1-2 quota-free requests, so re-running it is cheaper than persisting it).
  If any FieldInfo chunk fails, the run's status is "ok_with_errors", never
  plain "ok", and the failing chunk indices are kept in progress.json.
- If FieldListRequest is not entitled on this seat, the script says so plainly
  and exits non-zero. That is itself a useful, publishable answer — the report
  that prompted this work listed it as an open question.
=============================================================================
"""

import argparse
import json
import os
import sys
import time
import traceback
from datetime import datetime

sys.path.insert(0, "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg")

import blpapi  # noqa: E402
import pandas as pd  # noqa: E402

import quota_guard  # noqa: E402
from bbg import detect_vm_ip  # noqa: E402

SERVICE = "//blp/apiflds"

# quota_guard._normalize_service only knows the two services that can actually
# breach a quota ("bql", "refdata") and raises ValueError on anything else, so
# //blp/apiflds cannot be passed through under its own name. It is mapped to
# "refdata" because it is a non-BQL request/response service: that blocks this
# script under a terminal-wide OR refdata stop (conservative), while allowing it
# under a BQL-compute-only stop — which is exactly the policy quota_guard itself
# declares (`refdata_allowed: true` under a bql-scoped stop). Arjun's call,
# 2026-08-08. Do NOT widen this to bypass a terminal-wide stop.
GUARD_SERVICE = "refdata"
DISCOVERY_DIR = "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery"
DEFAULT_BASELINE = (
    "/Users/arjundivecha/.claude/skills/bloomberg-skill/references/external/"
    "bloomberg_field_catalog.parquet"
)

# FieldInfoRequest ids per request. Conservative: the per-request cap is not
# documented anywhere we have. Raise only after a chunk of this size is proven.
INFO_CHUNK = 100
EVENT_TIMEOUT_MS = 180_000

_LOG_FH = None


def log(msg):
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    if _LOG_FH:
        _LOG_FH.write(line + "\n")
        _LOG_FH.flush()


def atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str)
    os.rename(tmp, path)


def atomic_parquet(df, path):
    tmp = path + ".tmp"
    df.to_parquet(tmp, index=False)
    os.rename(tmp, path)


# --------------------------------------------------------------------------
# session plumbing (mirrors research/bloomberg_harvest.py, which is proven
# against this Parallels bridge)
# --------------------------------------------------------------------------

def open_session(host):
    opts = blpapi.SessionOptions()
    opts.setServerHost(host)
    opts.setServerPort(8194)
    s = blpapi.Session(opts)
    if not s.start():
        raise ConnectionError(f"Could not start BLPAPI session to {host}:8194")
    if not s.openService(SERVICE):
        raise ConnectionError(f"cannot open {SERVICE}")
    return s


def send_guarded(session, request, operation):
    """Every sendRequest goes through the quota hard stop. Fail closed."""
    quota_guard.assert_bloomberg_calls_allowed(GUARD_SERVICE)
    log(f"  -> sendRequest {operation}")
    session.sendRequest(request)


def collect_messages(session, operation, on_partial=None):
    """Drain events until RESPONSE.

    on_partial(msgs_so_far) is called after every event so callers can persist
    incrementally. A TIMEOUT raises, but the caller keeps whatever arrived.
    """
    msgs = []
    while True:
        ev = session.nextEvent(EVENT_TIMEOUT_MS)
        if ev.eventType() == blpapi.Event.TIMEOUT:
            raise TimeoutError(
                f"{operation}: no event for {EVENT_TIMEOUT_MS/1000:.0f}s "
                f"({len(msgs)} messages received so far)"
            )
        for m in ev:
            check_quota_error(m, operation)
            msgs.append(m)
        if on_partial:
            on_partial(msgs)
        if ev.eventType() == blpapi.Event.RESPONSE:
            return msgs


def check_quota_error(msg, operation):
    text = str(msg)
    if quota_guard.is_quota_error(text):
        quota_guard.record_quota_breach(
            source="bloomberg_field_audit.py",
            operation=operation,
            payload=text,
            service=GUARD_SERVICE,
            context={"note": f"{SERVICE} metadata request returned a quota marker"},
        )
        raise quota_guard.BloombergHardStop(
            f"QUOTA ERROR on {operation} — hard stop recorded. STOP, do not retry.\n{text[:600]}"
        )


# --------------------------------------------------------------------------
# response parsing
# --------------------------------------------------------------------------

def parse_field_data(msg):
    """Yield dicts from a fieldResponse's fieldData array.

    Each entry carries either `fieldInfo` (good) or `fieldError` (invalid id).
    Both are surfaced — errors are never silently dropped.
    """
    if not msg.hasElement("fieldData"):
        return
    arr = msg.getElement("fieldData")
    for i in range(arr.numValues()):
        fd = arr.getValueAsElement(i)
        fid = fd.getElementAsString("id") if fd.hasElement("id") else ""
        if fd.hasElement("fieldError"):
            fe = fd.getElement("fieldError")
            yield {
                "field_id": fid,
                "mnemonic": "",
                "description": "",
                "datatype": "",
                "category": "",
                "overrides": "",
                "field_error": (
                    fe.getElementAsString("message") if fe.hasElement("message") else str(fe)
                ),
            }
            continue
        if not fd.hasElement("fieldInfo"):
            yield {
                "field_id": fid, "mnemonic": "", "description": "", "datatype": "",
                "category": "", "overrides": "", "field_error": "no fieldInfo element",
            }
            continue
        fi = fd.getElement("fieldInfo")

        def s(name):
            """Read a fieldInfo element as a string.

            LESSON (2026-08-08): in FieldInfoRequest responses `categoryName` is
            an ARRAY element that is frequently EMPTY — hasElement() is True but
            numValues() is 0, and getElementAsString() then raises
            IndexOutOfRangeException. This killed all 161 chunks of the first
            audit run. Treat every element as possibly-array, possibly-empty.
            """
            if not fi.hasElement(name):
                return ""
            el = fi.getElement(name)
            try:
                if el.isArray():
                    return ";".join(el.getValueAsString(j) for j in range(el.numValues()))
                return el.getValueAsString()
            except Exception:
                return ""

        overrides = s("overrides")
        yield {
            "field_id": fid,
            "mnemonic": s("mnemonic"),
            "description": s("description"),
            "datatype": s("datatype"),
            "category": s("categoryName"),
            "overrides": overrides,
            "field_error": "",
        }


# --------------------------------------------------------------------------
# Stage A — the census
# --------------------------------------------------------------------------

def stage_a_enumerate(session, run_dir, progress):
    out_path = os.path.join(run_dir, "field_list_enumeration.parquet")
    if progress.get("stage_a_done") and os.path.exists(out_path):
        df = pd.read_parquet(out_path)
        log(f"[stage A] resumed: {len(df)} rows already enumerated")
        return df, progress["field_types_used"]

    svc = session.getService(SERVICE)

    # "All" is the value we want but is not documented in any guide we hold
    # (the official snippet only shows "Static"). Try it; if the schema rejects
    # it, union the two documented values instead.
    field_type_plans = [["All"], ["Static", "RealTime"]]
    rows, used = [], []
    last_err = None

    for plan in field_type_plans:
        rows, used = [], []
        try:
            for ftype in plan:
                req = svc.createRequest("FieldListRequest")
                req.set("fieldType", ftype)          # raises if the enum is invalid
                req.set("returnFieldDocumentation", False)

                partial_path = out_path + ".partial"

                def on_partial(msgs, _ft=ftype):
                    n = len(msgs)
                    if n and n % 10 == 0:
                        log(f"  ... {n} messages buffered for fieldType={_ft}")

                send_guarded(session, req, f"FieldListRequest[{ftype}]")
                try:
                    msgs = collect_messages(session, f"FieldListRequest[{ftype}]", on_partial)
                except TimeoutError:
                    if rows:
                        atomic_parquet(pd.DataFrame(rows), partial_path)
                        log(f"!! TIMEOUT — partial enumeration saved to {partial_path}")
                    raise

                n_before = len(rows)
                for m in msgs:
                    for r in parse_field_data(m):
                        r["field_type_requested"] = ftype
                        rows.append(r)
                log(f"[stage A] fieldType={ftype}: {len(rows) - n_before} field records")
                used.append(ftype)
                time.sleep(0.5)
            if rows:
                break  # plan succeeded
            log(f"[stage A] fieldType plan {plan} returned ZERO records — trying the next plan")
        except quota_guard.BloombergHardStop:
            raise
        except (blpapi.Exception, ValueError, KeyError, TypeError) as e:
            last_err = e
            log(f"[stage A] fieldType plan {plan} rejected by the schema: {e!r}")
            continue

    if not rows:
        raise RuntimeError(
            "FieldListRequest returned no field records. Either the request type is "
            f"not entitled on this seat, or the schema rejected every fieldType plan. "
            f"Last error: {last_err!r}"
        )

    df = pd.DataFrame(rows).drop_duplicates(subset=["field_id", "field_type_requested"])
    atomic_parquet(df, out_path)
    progress["stage_a_done"] = True
    progress["field_types_used"] = used
    atomic_json(os.path.join(run_dir, "progress.json"), progress)
    log(f"[stage A] DONE: {df['field_id'].nunique()} unique field IDs enumerated "
        f"(fieldTypes: {', '.join(used)}) -> {out_path}")
    return df, used


# --------------------------------------------------------------------------
# Stage C — backfill metadata for the gaps
# --------------------------------------------------------------------------

def stage_c_field_info(session, run_dir, progress, missing_ids):
    out_path = os.path.join(run_dir, "field_catalog_gaps.parquet")
    rows = []
    if os.path.exists(out_path):
        rows = pd.read_parquet(out_path).to_dict("records")
    done = set(progress.get("info_chunks_done", []))

    svc = session.getService(SERVICE)
    chunks = [missing_ids[i:i + INFO_CHUNK] for i in range(0, len(missing_ids), INFO_CHUNK)]
    log(f"[stage C] {len(missing_ids)} missing IDs in {len(chunks)} chunks of {INFO_CHUNK}"
        f" ({len(done)} already done)")

    for idx, chunk in enumerate(chunks):
        if idx in done:
            continue
        try:
            req = svc.createRequest("FieldInfoRequest")
            id_el = req.getElement("id")
            for fid in chunk:
                id_el.appendValue(fid)
            req.set("returnFieldDocumentation", False)
            send_guarded(session, req, f"FieldInfoRequest[chunk {idx}]")
            msgs = collect_messages(session, f"FieldInfoRequest[chunk {idx}]")
            n_new = 0
            for m in msgs:
                for r in parse_field_data(m):
                    rows.append(r)
                    n_new += 1
            done.add(idx)
            progress["info_chunks_done"] = sorted(done)
            # a successful retry must clear the stale failure, or the run keeps
            # reporting "ok_with_errors" forever (hit on the 2026-08-08 resume)
            progress.get("info_errors", {}).pop(str(idx), None)
            atomic_parquet(pd.DataFrame(rows), out_path)
            atomic_json(os.path.join(run_dir, "progress.json"), progress)
            log(f"[stage C] chunk {idx + 1}/{len(chunks)}: +{n_new} records "
                f"(total {len(rows)})")
        except quota_guard.BloombergHardStop:
            raise
        except Exception as e:
            progress.setdefault("info_errors", {})[str(idx)] = repr(e)
            atomic_json(os.path.join(run_dir, "progress.json"), progress)
            log(f"[stage C] chunk {idx + 1}/{len(chunks)}: FAILED {e!r}")
        time.sleep(0.3)

    df = pd.DataFrame(rows)
    if not df.empty:
        atomic_parquet(df, out_path)
        xlsx = os.path.join(run_dir, "field_catalog_gaps.xlsx")
        df.to_excel(xlsx, index=False)
        log(f"[stage C] DONE: {len(df)} gap records -> {out_path} and {xlsx}")
    return df


# --------------------------------------------------------------------------
# Stage D — merge (opt-in, writes a NEW file only)
# --------------------------------------------------------------------------

def stage_d_merge(baseline_df, gaps_df, run_dir):
    if gaps_df.empty:
        log("[stage D] no gaps — nothing to merge")
        return None
    good = gaps_df[gaps_df["field_error"] == ""].copy()
    good["override_mnemonics"] = ""
    merged = pd.concat([baseline_df, good[baseline_df.columns.intersection(good.columns)]],
                       ignore_index=True)
    # override IDs ARE field IDs — self-join resolves them to mnemonics
    id2mn = dict(zip(merged["field_id"], merged["mnemonic"]))

    def resolve(ov):
        if not ov:
            return ""
        return ";".join(id2mn.get(x, x) for x in str(ov).split(";") if x)

    merged["override_mnemonics"] = merged["overrides"].map(resolve)
    out = os.path.join(run_dir, "field_catalog_v2.parquet")
    atomic_parquet(merged, out)
    log(f"[stage D] merged catalog ({len(merged)} rows, "
        f"{merged['field_id'].nunique()} unique fields) -> {out}")
    log("[stage D] the archived catalog was NOT modified — promote manually if the diff looks right")
    return out


# --------------------------------------------------------------------------

def main():
    global _LOG_FH
    ap = argparse.ArgumentParser(description="Audit the Bloomberg field catalog for completeness")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE, help="catalog parquet to diff against")
    ap.add_argument("--resume", default=None, help="existing run directory to resume")
    ap.add_argument("--merge", action="store_true", help="also write field_catalog_v2.parquet")
    ap.add_argument("--dry-run", action="store_true", help="no Bloomberg contact; print the plan")
    args = ap.parse_args()

    if not os.path.exists(args.baseline):
        print(f"FATAL: baseline catalog not found: {args.baseline}", file=sys.stderr)
        return 2
    baseline = pd.read_parquet(args.baseline)
    base_ids = set(baseline["field_id"].astype(str))

    run_dir = args.resume or os.path.join(
        DISCOVERY_DIR, f"field_audit_{datetime.now():%Y%m%d_%H%M%S}")
    os.makedirs(run_dir, exist_ok=True)
    _LOG_FH = open(os.path.join(run_dir, "run.log"), "a")

    log(f"run directory: {run_dir}")
    log(f"baseline: {args.baseline}")
    log(f"baseline: {len(baseline)} rows, {len(base_ids)} unique field IDs")

    if args.dry_run:
        log("DRY RUN — no Bloomberg contact.")
        log("Plan: FieldListRequest(All | Static+RealTime, docs off) -> diff vs baseline "
            f"-> FieldInfoRequest for missing IDs in chunks of {INFO_CHUNK}.")
        log("Expected data-quota cost: ZERO (metadata service, no securities named).")
        return 0

    try:
        quota_guard.assert_bloomberg_calls_allowed(GUARD_SERVICE)
    except quota_guard.BloombergHardStop as e:
        log(f"FATAL: hard stop active — {e}")
        return 3

    progress = {}
    ppath = os.path.join(run_dir, "progress.json")
    if os.path.exists(ppath):
        progress = json.load(open(ppath))

    t0 = time.time()
    summary = {
        "run_dir": run_dir,
        "baseline_path": args.baseline,
        "baseline_rows": int(len(baseline)),
        "baseline_unique_fields": len(base_ids),
        "started": datetime.now().isoformat(),
    }
    session = None
    try:
        host = detect_vm_ip()
        log(f"connecting to {host}:8194")
        session = open_session(host)

        enum_df, ftypes = stage_a_enumerate(session, run_dir, progress)
        enum_ids = set(enum_df["field_id"].astype(str)) - {""}
        missing = sorted(enum_ids - base_ids)
        extra = sorted(base_ids - enum_ids)

        summary.update({
            "field_types_used": ftypes,
            "enumerated_unique_fields": len(enum_ids),
            "missing_from_baseline": len(missing),
            "in_baseline_not_enumerated": len(extra),
            "baseline_coverage_pct": round(100 * len(base_ids & enum_ids) / max(len(enum_ids), 1), 2),
        })
        atomic_json(os.path.join(run_dir, "audit_summary.json"), summary)

        log("=" * 70)
        log(f"CENSUS: FieldListRequest sees {len(enum_ids)} unique fields")
        log(f"        baseline catalog has  {len(base_ids)}")
        log(f"        MISSING from baseline {len(missing)}  "
            f"(baseline covers {summary['baseline_coverage_pct']}% of the census)")
        log(f"        in baseline but NOT enumerated: {len(extra)} "
            f"(expected ~0; a non-zero count means FieldListRequest is itself partial)")
        log("=" * 70)

        gaps = pd.DataFrame()
        if missing:
            gaps = stage_c_field_info(session, run_dir, progress, missing)
        else:
            log("No gaps. The 88-searchSpec harvest was a complete census after all.")

        if args.merge:
            stage_d_merge(baseline, gaps, run_dir)

        n_chunk_errors = len(progress.get("info_errors", {}))
        summary["info_chunk_errors"] = n_chunk_errors
        summary["failed_chunk_indices"] = sorted(progress.get("info_errors", {}).keys())
        summary["elapsed_sec"] = round(time.time() - t0, 1)
        summary["status"] = "ok_with_errors" if n_chunk_errors else "ok"
        summary["finished"] = datetime.now().isoformat()
        atomic_json(os.path.join(run_dir, "audit_summary.json"), summary)
        if n_chunk_errors:
            log(f"!! {n_chunk_errors} FieldInfo chunk(s) FAILED — the gap file is INCOMPLETE. "
                f"Re-run with --resume {run_dir} to retry only the failed chunks.")
        log(f"DONE ({summary['status']}) in {summary['elapsed_sec']}s — {run_dir}")
        return 0 if not n_chunk_errors else 4

    except Exception as e:
        summary["status"] = "FAILED"
        summary["error"] = repr(e)
        summary["traceback"] = traceback.format_exc()
        summary["elapsed_sec"] = round(time.time() - t0, 1)
        atomic_json(os.path.join(run_dir, "audit_summary.json"), summary)
        log(f"FAILED: {e!r}")
        log(traceback.format_exc())
        return 1
    finally:
        if session is not None:
            try:
                session.stop()
            except Exception:
                pass
        if _LOG_FH:
            _LOG_FH.close()


if __name__ == "__main__":
    sys.exit(main())
