from __future__ import annotations

import json

import pytest

import quota_guard
from bbg import BBG, BloombergQuotaError


def isolate_guard(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv(
        "OPUSBLOOMBERG_HARD_STOP_PATH", str(tmp_path / "BLOOMBERG_HARD_STOP.json")
    )
    monkeypatch.setenv(
        "OPUSBLOOMBERG_INCIDENT_DIR", str(tmp_path / "quota_incidents")
    )


def test_nested_marker_detection_is_specific() -> None:
    payload = {
        "responseExceptions": [
            {"message": "#N/A BQL Compute Capacity: request is blocked"}
        ]
    }
    markers = quota_guard.matched_quota_markers(payload)
    assert "bql compute capacity" in markers
    assert "request is blocked" in markers
    assert quota_guard.is_quota_error(payload)
    assert not quota_guard.is_quota_error("User not authorized to use BQL")
    assert not quota_guard.is_quota_error("#N/A Invalid Field")
    assert not quota_guard.is_quota_error("-3001.000000")
    assert quota_guard.is_quota_error({"responseError": {"code": -3001}})


def test_record_persists_exact_evidence_and_activates_stop(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    payload = {"message": "#N/A Daily Capacity", "code": -4001}
    incident_path = quota_guard.record_quota_breach(
        source="test",
        operation="unit test pull",
        payload=payload,
        context={"batch": ["AAPL US Equity"]},
        notify=False,
    )

    incident = json.loads(incident_path.read_text(encoding="utf-8"))
    assert incident["payload"] == payload
    assert "daily capacity" in incident["matched_markers"]
    assert incident["context"]["batch"] == ["AAPL US Equity"]
    assert quota_guard.status()["hard_stop_active"] is True
    with pytest.raises(quota_guard.BloombergHardStop):
        quota_guard.assert_bloomberg_calls_allowed()


def test_bql_compute_stop_allows_refdata_but_blocks_bql(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="BQL unit test",
        payload="#N/A BQL Compute Capacity: request is blocked",
        service="bql",
        notify=False,
    )
    state = quota_guard.status()
    assert state["scope"] == "bql"
    assert state["bql_allowed"] is False
    assert state["refdata_allowed"] is True
    with pytest.raises(quota_guard.BloombergHardStop):
        quota_guard.assert_bloomberg_calls_allowed("bql")
    quota_guard.assert_bloomberg_calls_allowed("refdata")


def test_daily_capacity_is_terminal_wide_even_when_seen_by_bql(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="BQL unit test",
        payload="#N/A Daily Capacity",
        service="bql",
        notify=False,
    )
    assert quota_guard.status()["scope"] == "terminal"
    with pytest.raises(quota_guard.BloombergHardStop):
        quota_guard.assert_bloomberg_calls_allowed("refdata")


def test_reclassify_archives_prior_scope(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="legacy incident",
        payload="#N/A BQL Compute Capacity",
        scope="terminal",
        notify=False,
    )
    archive = quota_guard.reclassify_hard_stop(
        scope="bql", reason="verified BQL-only incident", confirm="RECLASSIFY"
    )
    old = json.loads(archive.read_text(encoding="utf-8"))
    assert old["replacement_scope"] == "bql"
    assert quota_guard.status()["scope"] == "bql"
    quota_guard.assert_bloomberg_calls_allowed("refdata")


def test_clear_requires_confirmation_and_archives_reason(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="unit test pull",
        payload="#N/A Limit",
        notify=False,
    )
    with pytest.raises(ValueError):
        quota_guard.clear_hard_stop(reason="monthly reset", confirm="yes")

    archive = quota_guard.clear_hard_stop(
        reason="Bloomberg confirmed monthly reset", confirm="CLEAR"
    )
    cleared = json.loads(archive.read_text(encoding="utf-8"))
    assert cleared["active"] is False
    assert cleared["clearance_reason"] == "Bloomberg confirmed monthly reset"
    assert quota_guard.status()["hard_stop_active"] is False


def test_bbg_sends_nothing_while_stop_is_active(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="unit test pull",
        payload="#N/A Daily Capacity",
        notify=False,
    )

    class Session:
        calls = 0

        def sendRequest(self, request) -> None:
            self.calls += 1

    bbg = object.__new__(BBG)
    bbg.session = Session()
    with pytest.raises(BloombergQuotaError):
        bbg._send_request(object())
    assert bbg.session.calls == 0


def test_bbg_refdata_send_is_allowed_during_bql_only_stop(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)
    quota_guard.record_quota_breach(
        source="test",
        operation="BQL unit test",
        payload="#N/A BQL Compute Capacity",
        service="bql",
        notify=False,
    )

    class Session:
        calls = 0

        def sendRequest(self, request) -> None:
            self.calls += 1

    bbg = object.__new__(BBG)
    bbg.session = Session()
    bbg._send_request(object())
    assert bbg.session.calls == 1


def test_hist_batch_multi_builds_fiscal_overrides(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    isolate_guard(monkeypatch, tmp_path)

    class ArrayElement:
        def __init__(self):
            self.values = []

        def appendValue(self, value):
            self.values.append(value)

    class Override:
        def __init__(self):
            self.values = {}

        def setElement(self, key, value):
            self.values[key] = value

    class Overrides:
        def __init__(self):
            self.values = []

        def appendElement(self):
            value = Override()
            self.values.append(value)
            return value

    class Request:
        def __init__(self):
            self.elements = {
                "securities": ArrayElement(),
                "fields": ArrayElement(),
                "overrides": Overrides(),
            }
            self.settings = {}

        def getElement(self, name):
            return self.elements[name]

        def set(self, name, value):
            self.settings[name] = value

    request = Request()

    class Service:
        def createRequest(self, name):
            assert name == "HistoricalDataRequest"
            return request

    class Session:
        calls = 0

        def sendRequest(self, value):
            assert value is request
            self.calls += 1

    bbg = object.__new__(BBG)
    bbg._service = Service()
    bbg.session = Session()
    bbg._drain = lambda timeout_total: []
    result = bbg.hist_batch_multi(
        ["AAPL US Equity"],
        ["CF_CASH_FROM_OPER", "CF_CASH_FROM_INV_ACT"],
        "19000101",
        "20260630",
        periodicity="YEARLY",
        periodicity_adjustment="FISCAL",
        overrides={
            "FUND_PER": "Y",
            "FA_FILING_STATUS": "LR",
            "FUNDAMENTAL_PUBLIC_DATE": "20260630",
        },
    )
    assert result == {"AAPL US Equity": []}
    assert request.settings["periodicitySelection"] == "YEARLY"
    assert request.settings["periodicityAdjustment"] == "FISCAL"
    assert {row.values["fieldId"]: row.values["value"] for row in request.elements["overrides"].values} == {
        "FUND_PER": "Y",
        "FA_FILING_STATUS": "LR",
        "FUNDAMENTAL_PUBLIC_DATE": "20260630",
    }


def test_ping_propagates_quota_instead_of_masking_it() -> None:
    bbg = object.__new__(BBG)

    def quota_failure(*args, **kwargs):
        raise BloombergQuotaError("capacity")

    bbg.ref = quota_failure
    with pytest.raises(BloombergQuotaError):
        bbg.ping()
