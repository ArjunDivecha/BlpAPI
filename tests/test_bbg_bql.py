"""Offline tests for BBG.bql / bql_tables (no Bloomberg connection).

Run: .venv/bin/python -m pytest tests/test_bbg_bql.py -q
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RESULT = {
    "results": {
        "px_last": {
            "idColumn": {"values": ["IBM US Equity", "AAPL US Equity"]},
            "valuesColumn": {"values": [250.1, 230.4]},
            "secondaryColumns": [{"name": "DATE", "values": ["2026-09-18", "2026-09-18"]},
                                 {"name": "CURRENCY", "values": ["USD", "USD"]}],
        }
    },
    "responseExceptions": [],
}


class Elem:
    def __init__(self, name="sendQuery", value=None):
        self._name, self._value, self.children = name, value, {}

    def name(self):
        return self._name

    def hasElement(self, _):
        return False

    def getElement(self, n):
        return self.children.setdefault(n, Elem(n))

    def setElement(self, k, v):
        self.children[k] = v

    def getValueAsString(self):
        return self._value


class Req:
    def __init__(self):
        self.el = Elem()
        self.expression = None

    def set(self, k, v):
        self.expression = v

    def getElement(self, n):
        return self.el.getElement(n)

    def asElement(self):
        return self.el


class Msg:
    def __init__(self, payload):
        self.payload = payload

    def asElement(self):
        return Elem("result", json.dumps(self.payload))

    def toPy(self):
        return {"result": json.dumps(self.payload)}


class Ev:
    def __init__(self, t, msgs):
        self.t, self.msgs = t, msgs

    def eventType(self):
        return self.t

    def __iter__(self):
        return iter(self.msgs)


class Svc:
    def __init__(self):
        self.reqs = []

    def createRequest(self, name):
        assert name == "sendQuery"
        r = Req()
        self.reqs.append(r)
        return r


class Sess:
    def __init__(self, payload):
        self.svc, self.payload, self.sent = Svc(), payload, []

    def openService(self, uri):
        return uri == "//blp/bqlsvc"

    def getService(self, uri):
        return self.svc

    def sendRequest(self, r, *a, **k):
        self.sent.append(r)

    def nextEvent(self, _):
        import blpapi
        return Ev(blpapi.Event.RESPONSE, [Msg(self.payload)])


@pytest.fixture
def bbgmod(tmp_path, monkeypatch):
    monkeypatch.setenv("OPUSBLOOMBERG_GATE_DIR", str(tmp_path))
    monkeypatch.setenv("OPUSBLOOMBERG_HARD_STOP_PATH", str(tmp_path / "STOP.json"))
    monkeypatch.setenv("OPUSBLOOMBERG_INCIDENT_DIR", str(tmp_path / "inc"))
    (tmp_path / "logs").mkdir()
    # Reload only master_ledger (its LOG_DIR is fixed at import). Reloading
    # bbg or budget_gate would swap exception classes other tests imported.
    import master_ledger, budget_gate, bbg
    importlib.reload(master_ledger)
    budget_gate._hits_cache.update(day=None)
    yield bbg
    importlib.reload(master_ledger)


def make(bbg, payload):
    b = bbg.BBG(host="127.0.0.1")
    b.session = Sess(payload)
    return b


def test_bql_returns_parsed_result_and_tables(bbgmod, tmp_path):
    b = make(bbgmod, RESULT)
    res = b.bql("get(px_last) for(['IBM US Equity','AAPL US Equity'])")
    assert res["results"]["px_last"]["valuesColumn"]["values"] == [250.1, 230.4]
    req = b.session.svc.reqs[0]
    assert req.el.children["clientContext"].children["appName"] == "EXCEL"
    t = b.bql_tables(res)["px_last"]
    assert list(t.columns) == ["ID", "px_last", "DATE", "CURRENCY"] and len(t) == 2
    rows = (tmp_path / "logs" / "master_bloomberg_log.csv").read_text().splitlines()
    assert len(rows) == 2 and "sendQuery" in rows[1]   # went through gate + ledger


def test_bql_response_exception_raises(bbgmod):
    b = make(bbgmod, {"results": {}, "responseExceptions": [{"message": "Invalid field foo"}]})
    with pytest.raises(bbgmod.BloombergError, match="Invalid field foo"):
        b.bql("get(foo) for('IBM US Equity')")


def test_bql_capacity_marker_trips_bql_stop(bbgmod, tmp_path):
    b = make(bbgmod, {"results": {}, "responseExceptions": [
        {"message": "#N/A BQL Compute Capacity: request is blocked"}]})
    with pytest.raises(bbgmod.BloombergQuotaError):
        b.bql("get(px_last) for(members('SPX Index'))")
    stop = json.loads((tmp_path / "STOP.json").read_text())
    assert stop["active"] and stop["scope"] == "bql"
    # next BQL call is refused before sending; refdata is still allowed by a bql-only stop
    with pytest.raises(bbgmod.BloombergQuotaError):
        b.bql("get(px_last) for('IBM US Equity')")
    assert len(b.session.sent) == 1


def test_bql_refused_under_terminal_stop(bbgmod, tmp_path):
    b = make(bbgmod, RESULT)
    (tmp_path / "STOP.json").write_text(json.dumps({"active": True, "scope": "terminal"}))
    with pytest.raises(bbgmod.BloombergQuotaError):
        b.bql("get(px_last) for('IBM US Equity')")
    assert b.session.sent == []
