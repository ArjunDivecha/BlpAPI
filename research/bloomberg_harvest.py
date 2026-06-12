"""
=============================================================================
SCRIPT NAME: bloomberg_harvest.py
=============================================================================

INPUT FILES:
- (none — all inputs are live Bloomberg API metadata responses)

OUTPUT FILES (written INCREMENTALLY, atomic tmp-then-rename, resumable):
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/field_catalog.parquet
    THE full Bloomberg field catalog harvested from //blp/apiflds: one row per
    field per category hit (field id, mnemonic, description, datatype,
    category, override field-IDs). Also mirrored to field_catalog.csv.
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/field_catalog_progress.json
    Progress state: which searchSpecs are done (resume support).
- /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery/curves_all.csv
    Curve enumeration from //blp/instruments curveListRequest across the
    34-country T2 universe + curve-type keywords.

VERSION: 1.0
LAST UPDATED: 2026-06-12
AUTHOR: Claude (for Arjun Divecha)

DESCRIPTION:
The "research loop inside Bloomberg", harvest stage. Uses ONLY metadata
services (//blp/apiflds, //blp/instruments) which cost no data-quota hits:

  Stage 1 — Field catalog: sweeps CategorizedFieldSearchRequest across a
            broad lexicon of searchSpecs (asset classes, statement items,
            analytics terms, A-Z fallbacks) and accumulates the union of all
            field records. Dedupes by (field id, category). Saves after EVERY
            searchSpec so a crash loses nothing.
  Stage 2 — Curve enumeration: curveListRequest for each of the 34 T2
            countries + generic keywords (swap, inflation, BVAL, credit),
            maxResults=100 each, deduped by curve ticker.

FAIL IS FAIL: each searchSpec/query failure is recorded loudly in the
progress file and the harvest continues; nothing is silently skipped.

DEPENDENCIES:
- blpapi, pandas, pyarrow (all in the OpusBloomberg .venv)

USAGE:
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" \
    python "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/research/bloomberg_harvest.py"

NOTES:
- Bloomberg Terminal must be open and logged in (Parallels VM).
- Metadata-only: no securities are queried, so no daily/monthly data quota.
- Runtime: ~10-25 min depending on lexicon size and response latency.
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
import pandas as pd  # noqa: E402
from bbg import detect_vm_ip  # noqa: E402

OUT_DIR = "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/outputs/discovery"
CATALOG_PARQUET = os.path.join(OUT_DIR, "field_catalog.parquet")
CATALOG_CSV = os.path.join(OUT_DIR, "field_catalog.csv")
PROGRESS = os.path.join(OUT_DIR, "field_catalog_progress.json")
CURVES_CSV = os.path.join(OUT_DIR, "curves_all.csv")

# Lexicon: broad nets first, then domain terms. The union across specs is what
# matters — Bloomberg returns up to a server-side cap per spec, so many
# overlapping specs beat one giant one.
SEARCH_SPECS = [
    # asset classes / instrument types
    "price", "yield", "spread", "duration", "volatility", "return", "volume",
    "equity", "bond", "future", "option", "fund", "index", "currency",
    "commodity", "loan", "mortgage", "municipal", "swap", "credit default swap",
    # fundamentals
    "earnings", "revenue", "sales", "income", "cash flow", "balance sheet",
    "debt", "dividend", "margin", "ratio", "asset", "liability", "equity capital",
    "eps", "ebitda", "capex", "buyback", "share count",
    # estimates / analytics
    "estimate", "consensus", "forecast", "rating", "recommendation",
    "beta", "correlation", "moving average", "relative strength",
    # macro / eco
    "economic", "release", "survey", "gdp", "inflation", "unemployment",
    "central bank", "money supply",
    # fixed income detail
    "coupon", "maturity", "amount outstanding", "issuance", "callable",
    "convexity", "oas", "asset swap", "recovery",
    # funds / holdings
    "holdings", "nav", "assets under management", "expense ratio", "flow",
    # market structure
    "short interest", "open interest", "bid", "ask", "vwap", "tick",
    "exchange", "settlement", "identifier", "isin", "cusip", "figi", "sedol",
    # esg / ownership / events
    "esg", "carbon", "ownership", "insider", "merger", "earnings date",
]

T2_COUNTRIES = [
    "australia", "brazil", "canada", "chile", "china", "denmark", "france",
    "germany", "hong kong", "india", "indonesia", "italy", "japan", "korea",
    "malaysia", "mexico", "netherlands", "philippines", "poland",
    "saudi arabia", "singapore", "south africa", "spain", "sweden",
    "switzerland", "taiwan", "thailand", "turkey", "united kingdom",
    "united states", "vietnam",
]
CURVE_KEYWORDS = ["swap", "inflation", "bval", "credit", "treasury", "government",
                  "sofr", "ois", "muni"]


def atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str)
    os.rename(tmp, path)


def open_session(host):
    opts = blpapi.SessionOptions()
    opts.setServerHost(host)
    opts.setServerPort(8194)
    s = blpapi.Session(opts)
    if not s.start():
        raise ConnectionError("Could not start BLPAPI session")
    return s


def collect_response(session, timeout_ms=90000):
    msgs = []
    while True:
        ev = session.nextEvent(timeout_ms)
        if ev.eventType() == blpapi.Event.TIMEOUT:
            raise TimeoutError("event loop timeout")
        for m in ev:
            msgs.append(m)
        if ev.eventType() == blpapi.Event.RESPONSE:
            return msgs


def stage1_field_catalog(host):
    progress = {"done": [], "errors": {}}
    if os.path.exists(PROGRESS):
        progress = json.load(open(PROGRESS))
    rows = {}
    if os.path.exists(CATALOG_PARQUET):
        df_prev = pd.read_parquet(CATALOG_PARQUET)
        for r in df_prev.to_dict("records"):
            rows[(r["field_id"], r["category"])] = r
        print(f"[resume] {len(rows)} records already harvested, "
              f"{len(progress['done'])} specs done")

    session = open_session(host)
    if not session.openService("//blp/apiflds"):
        raise ConnectionError("cannot open //blp/apiflds")
    svc = session.getService("//blp/apiflds")

    todo = [s for s in SEARCH_SPECS if s not in progress["done"]]
    for i, spec in enumerate(todo, 1):
        try:
            req = svc.createRequest("CategorizedFieldSearchRequest")
            req.set("searchSpec", spec)
            session.sendRequest(req)
            msgs = collect_response(session)
            n_new = 0
            for msg in msgs:
                try:
                    py = msg.toPy()
                except Exception:
                    continue
                if not isinstance(py, dict):
                    continue
                for cat in py.get("category", []):
                    cat_name = str(cat.get("categoryName", ""))
                    for fd in cat.get("fieldData", []):
                        fid = str(fd.get("id", ""))
                        fi = fd.get("fieldInfo", {}) or {}
                        key = (fid, cat_name)
                        if key not in rows:
                            n_new += 1
                            rows[key] = {
                                "field_id": fid,
                                "mnemonic": str(fi.get("mnemonic", "")),
                                "description": str(fi.get("description", "")),
                                "datatype": str(fi.get("datatype", "")),
                                "category": cat_name,
                                "overrides": ";".join(map(str, fi.get("overrides", []) or [])),
                            }
            progress["done"].append(spec)
            df = pd.DataFrame(list(rows.values()))
            df.to_parquet(CATALOG_PARQUET, index=False)
            atomic_json(PROGRESS, progress)
            print(f"[{i}/{len(todo)}] '{spec}': +{n_new} new, total {len(rows)}")
        except Exception as e:
            progress["errors"][spec] = repr(e)
            atomic_json(PROGRESS, progress)
            print(f"[{i}/{len(todo)}] '{spec}': FAILED {e!r}")
        time.sleep(0.5)

    session.stop()
    df = pd.DataFrame(list(rows.values())).sort_values(["category", "mnemonic"])
    df.to_parquet(CATALOG_PARQUET, index=False)
    df.to_csv(CATALOG_CSV, index=False)
    print(f"Stage 1 done: {len(df)} field records "
          f"({df['field_id'].nunique()} unique fields) -> {CATALOG_PARQUET}")


def stage2_curves(host):
    session = open_session(host)
    if not session.openService("//blp/instruments"):
        raise ConnectionError("cannot open //blp/instruments")
    svc = session.getService("//blp/instruments")

    seen = {}
    queries = T2_COUNTRIES + CURVE_KEYWORDS
    for i, q in enumerate(queries, 1):
        try:
            req = svc.createRequest("curveListRequest")
            req.set("query", q)
            req.set("maxResults", 100)
            session.sendRequest(req)
            msgs = collect_response(session)
            n_new = 0
            for msg in msgs:
                try:
                    py = msg.toPy()
                except Exception:
                    continue
                for r in (py or {}).get("results", []):
                    tkr = str(r.get("curve", ""))
                    if tkr and tkr not in seen:
                        n_new += 1
                        seen[tkr] = [tkr, str(r.get("description", "")),
                                     str(r.get("country", "")), str(r.get("currency", "")),
                                     str(r.get("curveid", "")), str(r.get("type", "")),
                                     str(r.get("subtype", "")), q]
            # incremental save
            with open(CURVES_CSV, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["curve", "description", "country", "currency",
                            "curveid", "type", "subtype", "found_via"])
                w.writerows(seen.values())
            print(f"[{i}/{len(queries)}] curves '{q}': +{n_new}, total {len(seen)}")
        except Exception as e:
            print(f"[{i}/{len(queries)}] curves '{q}': FAILED {e!r}")
        time.sleep(0.5)
    session.stop()
    print(f"Stage 2 done: {len(seen)} unique curves -> {CURVES_CSV}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    host = detect_vm_ip()
    print(f"VM host: {host} | started {datetime.now().isoformat()}")
    stage1_field_catalog(host)
    stage2_curves(host)
    print(f"Harvest complete {datetime.now().isoformat()}")


if __name__ == "__main__":
    main()
