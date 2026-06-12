"""
=============================================================================
SCRIPT NAME: bloomberg_discovery.py
=============================================================================

INPUT FILES:
- (none — all inputs are live Bloomberg API responses)

OUTPUT FILES (all written INCREMENTALLY, atomic tmp-then-rename, resumable):
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/discovery_results.json
    Master results file: one top-level key per phase, updated after EVERY
    phase completes (crash-safe progress).
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/candidate_audit.csv
    Phase A: per-ticker SECURITY_NAME/PX_LAST verdicts for web-sourced candidates.
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/curve_list.csv
    Phase B: curve tickers enumerated from //blp/instruments curveListRequest.
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/field_categories_sample.csv
    Phase C: sample field-metadata harvest from //blp/apiflds (shape test for
    the future full 24k-field harvest).
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/quota_log.csv
    Append-only log of every data request with estimated hit counts.

VERSION: 1.0
LAST UPDATED: 2026-06-12
AUTHOR: Claude (for Arjun Divecha)

DESCRIPTION:
First Bloomberg-NATIVE research pass for the bloomberg-skill knowledge base.
Instead of mining the web, this script mines Bloomberg itself over the
Desktop API (via the OpusBloomberg Parallels bridge):

  Phase A — Candidate audit (~15 data hits): pull SECURITY_NAME + PX_LAST for
            every web-sourced UNVERIFIED ticker candidate (CDX/iTraxx credit
            indices, CME FX futures roots, custom-roll futures tickers) so
            they can be promoted to proven-tickers.md or marked dead.
  Phase B — Ticker discovery (metadata, ~0 hits): //blp/instruments
            curveListRequest + govtListRequest + instrumentListRequest probes:
            does each work over DAPI, and what does it return?
  Phase C — Field-catalog shape test (metadata, ~0 hits): //blp/apiflds
            CategorizedFieldSearchRequest for one category to establish the
            response shape for a future full-catalog harvest.
  Phase D — BQL capability probes (~5 light BQL queries): which of the newly
            documented BQL functions work over THIS bridge with the EXCEL
            unlock: cds(), axes(), calendar(ECONOMIC_RELEASES), curveMembers().
  Phase E — BSRCH smoke test (//blp/exrsvc ExcelGetGridRequest, LIMIT=3):
            confirms the only API route to saved SRCH searches works here.

Every phase is independent; a failure in one is recorded and the next phase
still runs (results carry an "error" field — FAIL IS FAIL, errors are loud in
the output, never masked). Quota errors abort the REMAINING data phases
(STOP-not-retry rule) but metadata phases still run.

DEPENDENCIES:
- blpapi (3.25.12.1, in the OpusBloomberg .venv)
- pandas

USAGE:
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
    python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/research/bloomberg_discovery.py"

NOTES:
- Bloomberg Terminal must be open AND logged in on the Windows 11 Parallels VM.
- Estimated total data-quota cost: ~15-20 hits (candidates) + BQL compute for
  5 small queries. Metadata requests (apiflds/instruments) cost no data hits.
=============================================================================
"""

import csv
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg")

import blpapi  # noqa: E402
from bbg import BBG, detect_vm_ip  # noqa: E402

OUT_DIR = "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery"
RESULTS_PATH = os.path.join(OUT_DIR, "discovery_results.json")
QUOTA_LOG = os.path.join(OUT_DIR, "quota_log.csv")

QUOTA_ERROR_MARKERS = [
    "daily capacity", "dly lmt", "mth lmt", "bql compute capacity",
    "request is blocked", "#n/a limit", "-4001", "-4002",
]

results = {"run_started": datetime.now().isoformat(), "phases": {}}
quota_breached = False


def atomic_write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str)
    os.rename(tmp, path)


def save_phase(name, payload):
    results["phases"][name] = payload
    atomic_write_json(RESULTS_PATH, results)
    print(f"[saved] phase {name} -> {RESULTS_PATH}")


def log_quota(operation, est_hits, status, notes=""):
    new = not os.path.exists(QUOTA_LOG)
    with open(QUOTA_LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "script", "operation", "est_hits", "status", "notes"])
        w.writerow([datetime.now().isoformat(), "bloomberg_discovery.py",
                    operation, est_hits, status, notes])


def is_quota_error(text):
    t = str(text).lower()
    return any(m in t for m in QUOTA_ERROR_MARKERS)


# ---------------------------------------------------------------------------
# Phase A — candidate ticker audit via BBG.ref_batch
# ---------------------------------------------------------------------------
CANDIDATES = [
    # CDX / iTraxx credit indices (web research 2026-06-12)
    "ITRX EUR CDSI GEN 5Y Corp",
    "CDX IG CDSI GEN 5Y Corp",
    "CDX HY CDSI GEN 5Y Corp",
    "ITRX EUR CDSI S43 5Y Corp",
    "ITRXEBE Curncy",
    # single-name corporate CDS grammar check
    "MS CDS USD SR 5Y D14 Corp",
    "JPM CDS USD SR 5Y D14 Corp",
    # CME FX futures roots (generic front month)
    "ECA Curncy",
    "JYA Curncy",
    "BPA Curncy",
    "ADA Curncy",
    # custom-roll futures term-structure tickers (GFUT grammar)
    "CL1 R:03_0_N Comdty",
    "C 5 A:00_0_N Comdty",
    # BFIX existence probe
    "EURUSDT150 BFIX Curncy",
]


def phase_a(bbg):
    global quota_breached
    out = {"tickers": {}}
    try:
        batch = bbg.ref_batch(CANDIDATES, ["SECURITY_NAME", "NAME", "PX_LAST"])
        log_quota("ref_batch candidate audit", len(CANDIDATES) * 3, "ok")
        for tkr, data in batch.items():
            err = data.get("error") if isinstance(data, dict) else None
            if err and is_quota_error(err):
                quota_breached = True
            out["tickers"][tkr] = data
    except Exception as e:
        if is_quota_error(e):
            quota_breached = True
        out["error"] = repr(e)
        log_quota("ref_batch candidate audit", len(CANDIDATES) * 3, "FAILED", repr(e))
    # verdicts
    verdict_rows = []
    for tkr, data in out.get("tickers", {}).items():
        if isinstance(data, dict) and (data.get("SECURITY_NAME") or data.get("NAME")):
            verdict = "ALIVE"
        else:
            verdict = "DEAD/UNRESOLVED"
        verdict_rows.append([tkr, verdict,
                             (data or {}).get("SECURITY_NAME", ""),
                             (data or {}).get("PX_LAST", ""),
                             (data or {}).get("error", "")])
    with open(os.path.join(OUT_DIR, "candidate_audit.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "verdict", "security_name", "px_last", "error"])
        w.writerows(verdict_rows)
    out["summary"] = {v[0]: v[1] for v in verdict_rows}
    save_phase("A_candidate_audit", out)


# ---------------------------------------------------------------------------
# Low-level session helper for non-refdata services
# ---------------------------------------------------------------------------
def open_session(host):
    opts = blpapi.SessionOptions()
    opts.setServerHost(host)
    opts.setServerPort(8194)
    session = blpapi.Session(opts)
    if not session.start():
        raise ConnectionError("Could not start BLPAPI session")
    return session


def collect_response(session, timeout_ms=30000):
    msgs = []
    while True:
        ev = session.nextEvent(timeout_ms)
        if ev.eventType() == blpapi.Event.TIMEOUT:
            raise TimeoutError("event loop timeout")
        for msg in ev:
            msgs.append(msg)
        if ev.eventType() == blpapi.Event.RESPONSE:
            return msgs


def msg_to_py(msg):
    try:
        return msg.toPy()
    except Exception:
        return str(msg)


# ---------------------------------------------------------------------------
# Phase B — //blp/instruments probes (metadata)
# ---------------------------------------------------------------------------
def phase_b(host):
    out = {}
    try:
        session = open_session(host)
        if not session.openService("//blp/instruments"):
            raise ConnectionError("cannot open //blp/instruments")
        svc = session.getService("//blp/instruments")

        probes = {
            "instrumentListRequest": {"query": "iTraxx Europe", "maxResults": 10},
            "curveListRequest": {"query": "treasury", "maxResults": 10},
            "govtListRequest": {"query": "saudi", "maxResults": 10},
        }
        for req_name, params in probes.items():
            try:
                req = svc.createRequest(req_name)
                for k, v in params.items():
                    req.set(k, v)
                session.sendRequest(req)
                msgs = collect_response(session)
                out[req_name] = [msg_to_py(m) for m in msgs]
                print(f"[B] {req_name}: OK ({len(msgs)} msgs)")
            except Exception as e:
                out[req_name] = {"error": repr(e)}
                print(f"[B] {req_name}: FAILED {e!r}")
        session.stop()
    except Exception as e:
        out["error"] = repr(e)
    # flatten curve results to CSV if present
    try:
        rows = []
        for m in out.get("curveListRequest", []):
            if isinstance(m, dict):
                for r in m.get("results", []):
                    rows.append([r.get("curve", ""), r.get("description", ""),
                                 r.get("country", ""), r.get("currency", ""),
                                 r.get("curveid", ""), str(r.get("type", "")),
                                 str(r.get("subtype", ""))])
        if rows:
            with open(os.path.join(OUT_DIR, "curve_list.csv"), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["curve", "description", "country", "currency",
                            "curveid", "type", "subtype"])
                w.writerows(rows)
    except Exception as e:
        out["curve_csv_error"] = repr(e)
    save_phase("B_instruments_probes", out)


# ---------------------------------------------------------------------------
# Phase C — //blp/apiflds category shape test (metadata)
# ---------------------------------------------------------------------------
def phase_c(host):
    out = {}
    try:
        session = open_session(host)
        if not session.openService("//blp/apiflds"):
            raise ConnectionError("cannot open //blp/apiflds")
        svc = session.getService("//blp/apiflds")
        req = svc.createRequest("CategorizedFieldSearchRequest")
        req.set("searchSpec", "credit default swap")
        session.sendRequest(req)
        msgs = collect_response(session, timeout_ms=60000)
        rows = []
        for msg in msgs:
            py = msg_to_py(msg)
            if not isinstance(py, dict):
                continue
            for cat in py.get("category", []):
                cat_name = cat.get("categoryName", "")
                for fd in cat.get("fieldData", []):
                    fi = fd.get("fieldInfo", {})
                    rows.append([cat_name, fi.get("mnemonic", ""),
                                 fi.get("description", ""),
                                 fi.get("datatype", ""),
                                 ";".join(map(str, fi.get("overrides", []) or []))])
        out["n_fields"] = len(rows)
        with open(os.path.join(OUT_DIR, "field_categories_sample.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["category", "mnemonic", "description", "datatype", "overrides"])
            w.writerows(rows)
        print(f"[C] harvested {len(rows)} field records (sample searchSpec)")
        session.stop()
    except Exception as e:
        out["error"] = repr(e)
        print(f"[C] FAILED {e!r}")
    save_phase("C_apiflds_shape_test", out)


# ---------------------------------------------------------------------------
# Phase D — BQL capability probes (EXCEL unlock)
# ---------------------------------------------------------------------------
BQL_PROBES = {
    "cds_function": "get(cds_spread) for(cds('JPM US Equity', tenor=5Y))",
    "axes": ("let(#ax=axes();) get(security_des, #ax) "
             "for(filter(bondsuniv(ACTIVE), ticker=='SEB' and crncy()=='USD'))"),
    "calendar_eco": ("get(calendar(type=ECONOMIC_RELEASES, dates=range(0d,7d))) "
                     "for('US Country')"),
    "curve_members": ("get(id().tenor, rate(side=Mid).value) "
                      "for(curveMembers(['YCGT0025 Index'], tenors='5Y'))"),
    "group_bigresponse_fix": "get(group(px_last)) for(members('RAY Index'))",
}


def phase_d(host):
    global quota_breached
    out = {}
    if quota_breached:
        out["skipped"] = "quota breached earlier — STOP rule"
        save_phase("D_bql_probes", out)
        return
    try:
        session = open_session(host)
        if not session.openService("//blp/bqlsvc"):
            raise ConnectionError("cannot open //blp/bqlsvc")
        svc = session.getService("//blp/bqlsvc")
        for name, expr in BQL_PROBES.items():
            try:
                req = svc.createRequest("sendQuery")
                req.set("expression", expr)
                try:
                    req.getElement("clientContext").setElement("appName", "EXCEL")
                except blpapi.NotFoundException:
                    pass
                session.sendRequest(req)
                msgs = collect_response(session, timeout_ms=120000)
                payloads = [msg_to_py(m) for m in msgs]
                # detect responseExceptions
                exc = []
                for p in payloads:
                    if isinstance(p, dict) and p.get("responseExceptions"):
                        exc.extend(p["responseExceptions"])
                ok = not exc
                out[name] = {"ok": ok,
                             "exceptions": exc[:3] if exc else None,
                             "first_payload_keys": (list(payloads[0].keys())
                                                    if payloads and isinstance(payloads[0], dict)
                                                    else None)}
                if exc and any(is_quota_error(e) for e in exc):
                    quota_breached = True
                    out[name]["quota"] = True
                    break
                log_quota(f"bql probe {name}", 1, "ok" if ok else "exception")
                print(f"[D] {name}: {'OK' if ok else 'EXCEPTION'}")
            except Exception as e:
                out[name] = {"ok": False, "error": repr(e)}
                print(f"[D] {name}: FAILED {e!r}")
            time.sleep(2)
        session.stop()
    except Exception as e:
        out["error"] = repr(e)
    save_phase("D_bql_probes", out)


# ---------------------------------------------------------------------------
# Phase E — BSRCH smoke test (//blp/exrsvc)
# ---------------------------------------------------------------------------
def phase_e(host):
    out = {}
    try:
        session = open_session(host)
        if not session.openService("//blp/exrsvc"):
            raise ConnectionError("cannot open //blp/exrsvc")
        svc = session.getService("//blp/exrsvc")
        req = svc.createRequest("ExcelGetGridRequest")
        req.set("Domain", "FI:SRCHEX.@COCO")
        ov = req.getElement("Overrides").appendElement()
        ov.setElement("name", "LIMIT")
        ov.setElement("value", "3")
        session.sendRequest(req)
        msgs = collect_response(session, timeout_ms=60000)
        out["ok"] = True
        out["payloads"] = [msg_to_py(m) for m in msgs][:2]
        print(f"[E] BSRCH: OK ({len(msgs)} msgs)")
        session.stop()
    except Exception as e:
        out["ok"] = False
        out["error"] = repr(e)
        print(f"[E] BSRCH: FAILED {e!r}")
    save_phase("E_bsrch_smoke", out)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    host = detect_vm_ip()
    results["host"] = host
    print(f"VM host: {host}")

    with BBG(host=host) as bbg:
        if not bbg.ping():
            raise ConnectionError("ping failed — Terminal logged in?")
        print("ping OK — Terminal is live")
        phase_a(bbg)

    phase_b(host)
    phase_c(host)
    phase_d(host)
    phase_e(host)

    results["run_finished"] = datetime.now().isoformat()
    results["quota_breached"] = quota_breached
    atomic_write_json(RESULTS_PATH, results)
    print(f"\nDone. Results: {RESULTS_PATH}")


if __name__ == "__main__":
    main()
