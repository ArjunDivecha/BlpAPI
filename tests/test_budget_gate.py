"""Tests for budget_gate.py and opus_blpapi_hook.py. No Bloomberg connection.

Run: .venv/bin/python -m pytest tests/test_budget_gate.py -q
Every test relocates config/approvals/logs to a tmp dir via OPUSBLOOMBERG_GATE_DIR.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def gate(tmp_path, monkeypatch):
    monkeypatch.setenv("OPUSBLOOMBERG_GATE_DIR", str(tmp_path))
    monkeypatch.setenv("OPUSBLOOMBERG_HARD_STOP_PATH", str(tmp_path / "STOP.json"))
    monkeypatch.setenv("OPUSBLOOMBERG_INCIDENT_DIR", str(tmp_path / "incidents"))
    import master_ledger
    import budget_gate
    importlib.reload(master_ledger)  # LOG_DIR is fixed at import; budget_gate reads env per call
    (tmp_path / "logs").mkdir()
    (tmp_path / "budget_config.json").write_text(json.dumps(
        {"monthly_ceiling": 100, "daily_hit_ceiling": 1000, "free_new_per_caller_month": 10}))
    budget_gate._hits_cache.update(day=None)
    yield budget_gate
    importlib.reload(master_ledger)


def touch(tmp_path, key, names):
    (tmp_path / "logs" / f"touched_securities_{key}.json").write_text(json.dumps(sorted(names)))


def send_counter():
    calls = []
    return calls, (lambda: calls.append(1))


def names(prefix, n):
    return [f"{prefix}{i} US Equity" for i in range(n)]


def test_already_touched_names_are_free(gate, tmp_path):
    key = gate.month_key()
    touch(tmp_path, key, names("A", 95))
    calls, send = send_counter()
    gate.gated_send(None, send, caller="X", securities=names("A", 95), n_fields=1)
    assert calls == [1]


def test_allowance_then_refusal_nothing_sent(gate, tmp_path):
    calls, send = send_counter()
    gate.gated_send(None, send, caller="X", securities=names("B", 10), n_fields=1)
    with pytest.raises(gate.BloombergBudgetRefused) as ei:
        gate.gated_send(None, send, caller="X", securities=names("C", 1), n_fields=1)
    assert calls == [1]
    # other callers have their own allowance
    gate.gated_send(None, send, caller="Y", securities=names("D", 5), n_fields=1)
    assert calls == [1, 1]
    # refusal text must not look like a Bloomberg breach
    import quota_guard
    assert not quota_guard.is_quota_error(str(ei.value))
    assert (tmp_path / "logs" / "budget_refusals.csv").exists()
    assert not (tmp_path / "STOP.json").exists()


def test_options_chain_scenario_refused(gate, tmp_path):
    """Replays 2026-09-11: 476 new QQQ option contracts in one request."""
    opts = [f"QQQ US 10/16/26 C{k} Equity" for k in range(476)]
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused):
        gate.gated_send(None, send, caller="exp_overlay_fetch_bbg.py", securities=opts, n_fields=4)
    assert calls == []


def test_recurring_names_skip_allowance_but_count_to_ceiling(gate, tmp_path):
    key = gate.month_key()
    rec = names("R", 60)
    touch(tmp_path, gate._shift_month(key, 1), rec)
    touch(tmp_path, gate._shift_month(key, 2), rec)
    calls, send = send_counter()
    gate.gated_send(None, send, caller="ASADO", securities=rec, n_fields=1)  # 60 new, all recurring
    assert calls == [1]
    touch(tmp_path, key, rec + names("Z", 35))  # 95 touched
    with pytest.raises(gate.BloombergBudgetRefused, match="monthly ceiling"):
        gate.gated_send(None, send, caller="Q", securities=names("N", 6), n_fields=1)


def test_approval_allows_purchase_within_ceiling(gate, tmp_path):
    key = gate.month_key()
    assert gate.main(["approve", "--caller", "Global Data Mart", "--month", key,
                      "--names", "50", "--reason", "test", "--confirm", "APPROVE"]) == 0
    calls, send = send_counter()
    gate.gated_send(None, send, caller="Global Data Mart", securities=names("P", 50), n_fields=1)
    assert calls == [1]
    with pytest.raises(gate.BloombergBudgetRefused):  # approval exhausted, allowance too small
        gate.gated_send(None, send, caller="Global Data Mart", securities=names("PB", 20), n_fields=1)
    # approval for another caller does not help
    with pytest.raises(gate.BloombergBudgetRefused):
        gate.gated_send(None, send, caller="Other", securities=names("PC", 20), n_fields=1)


def test_approve_requires_confirm(gate):
    assert gate.main(["approve", "--caller", "X", "--month", gate.month_key(),
                      "--names", "5", "--reason", "r"]) == 2


def test_approval_cannot_pass_ceiling_unless_override(gate, tmp_path):
    key = gate.month_key()
    gate.main(["approve", "--caller", "G", "--month", key, "--names", "500",
               "--reason", "big", "--confirm", "APPROVE"])
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused, match="monthly ceiling"):
        gate.gated_send(None, send, caller="G", securities=names("M", 200), n_fields=1)
    gate.main(["approve", "--caller", "G", "--month", key, "--names", "500",
               "--reason", "big", "--override-ceiling", "--confirm", "APPROVE"])
    gate.gated_send(None, send, caller="G", securities=names("M", 200), n_fields=1)
    assert calls == [1]


def test_daily_hit_ceiling(gate, tmp_path):
    key = gate.month_key()
    touch(tmp_path, key, names("H", 90))
    calls, send = send_counter()
    gate.gated_send(None, send, caller="X", securities=names("H", 90), n_fields=10)  # 900 hits
    with pytest.raises(gate.BloombergBudgetRefused, match="daily ceiling"):
        gate.gated_send(None, send, caller="X", securities=names("H", 90), n_fields=2)
    assert calls == [1]


def test_hard_stop_blocks_before_budget(gate, tmp_path):
    import quota_guard
    quota_guard.record_quota_breach(source="t", operation="t",
                                    payload={"message": "Workflow review needed", "code": -4002},
                                    notify=False) if "notify" in quota_guard.record_quota_breach.__code__.co_varnames \
        else quota_guard.record_quota_breach(source="t", operation="t",
                                             payload={"message": "Workflow review needed", "code": -4002})
    calls, send = send_counter()
    with pytest.raises(quota_guard.BloombergHardStop):
        gate.gated_send(None, send, caller="X", securities=names("S", 1), n_fields=1)
    assert calls == []


def test_corrupt_usage_file_fails_closed(gate, tmp_path):
    (tmp_path / "logs" / f"gate_usage_{gate.month_key()}.json").write_text("{not json")
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused, match="cannot read"):
        gate.gated_send(None, send, caller="X", securities=names("K", 1), n_fields=1)
    assert calls == []


def test_ledger_charged_once_with_real_caller(gate, tmp_path):
    import master_ledger
    calls, send = send_counter()
    gate.gated_send(None, send, caller="ASADO", securities=names("L", 3), n_fields=2)
    rows = (tmp_path / "logs" / "master_bloomberg_log.csv").read_text().splitlines()
    assert len(rows) == 2 and ",ASADO," in rows[1]
    assert len(master_ledger.touched_this_month()) == 3


# ---------------------------------------------------------------- blpapi hook

class FakeSession:
    sent: list = []

    def sendRequest(self, request, *a, **k):
        FakeSession.sent.append(request)

    def subscribe(self, sl, *a, **k):
        FakeSession.sent.append(("sub", sl))

    def nextEvent(self, *a, **k):
        return None

    def tryNextEvent(self, *a, **k):
        return None


class FakeBlpapi:
    class Event:
        RESPONSE, PARTIAL_RESPONSE = 5, 6
    Session = None


def test_hook_gates_direct_sendrequest_and_no_double_charge(gate, tmp_path, monkeypatch):
    import opus_blpapi_hook
    fake = FakeBlpapi()
    fake.Session = type("Session", (FakeSession,), {})
    FakeSession.sent = []
    opus_blpapi_hook.patch(fake)
    s = fake.Session()
    monkeypatch.setattr("master_ledger._extract_securities", lambda r: list(r))
    monkeypatch.setattr("master_ledger._extract_field_count", lambda r: 1)
    monkeypatch.setattr("master_ledger._extract_request_type", lambda r: "ReferenceDataRequest")
    s.sendRequest(names("D", 5))
    assert len(FakeSession.sent) == 1
    with pytest.raises(gate.BloombergBudgetRefused):
        s.sendRequest(names("E", 20))
    assert len(FakeSession.sent) == 1
    # a bbg-style call: already inside the gate -> patched send passes through, charged once
    gate.gated_send(names("D", 5), lambda: s.sendRequest(names("D", 5)), caller="bbgcaller")
    rows = (tmp_path / "logs" / "master_bloomberg_log.csv").read_text().splitlines()
    assert len(rows) == 1 + 2  # header + direct + bbg-style (not 3 charges)


def test_hook_patches_real_blpapi_and_counts_subscriptions(gate, tmp_path):
    blpapi = pytest.importorskip("blpapi")
    import opus_blpapi_hook
    opus_blpapi_hook.patch(blpapi)
    assert getattr(blpapi.Session, "_opus_gate_patched")
    sl = blpapi.SubscriptionList()
    for n in names("SUB", 12):
        sl.add(f"//blp/mktdata/ticker/{n}", "LAST_PRICE")
    assert opus_blpapi_hook._subscription_securities(sl)[0] == "SUB0 US Equity"
    sess = blpapi.Session()  # never started: refusal must precede any send
    with pytest.raises(gate.BloombergBudgetRefused):
        sess.subscribe(sl)


def test_bql_request_is_checked_against_bql_scoped_stop(gate, tmp_path, monkeypatch):
    import quota_guard
    (tmp_path / "STOP.json").write_text(json.dumps(
        {"active": True, "scope": "bql", "incident_id": "t", "operation": "t"}))
    monkeypatch.setattr("master_ledger._extract_request_type", lambda r: r)
    calls, send = send_counter()
    with pytest.raises(quota_guard.BloombergHardStop):
        gate.gated_send("sendQuery", send, caller="ASADO", securities=[], n_fields=1)
    gate.gated_send("ReferenceDataRequest", send, caller="ASADO", securities=[], n_fields=1)
    assert calls == [1]


# ---------------------------------------------------------------------------
# options gate (2026-09-22)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("sec,expected", [
    ("QQQ US 10/16/26 C450 Equity", True),
    ("SPXW US 12/19/25 P4000 Index", True),
    ("SPX 12/19/25 P4000.5 Index", True),
    ("AAPL  250117C00150000 Equity", True),
    ("ESZ5C 5000 Index", True),
    ("CLF6P 60 Comdty", True),
    ("AAPL US Equity", False),
    ("SPX Index", False),
    ("ESZ5 Index", False),
    ("CL1 Comdty", False),
    ("EWZ US Equity", False),
])
def test_option_ticker_detection(gate, sec, expected):
    assert gate.is_option(sec) is expected


def test_single_new_option_refused_despite_free_allowance(gate, tmp_path):
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused, match="option contracts"):
        gate.gated_send(None, send, caller="X",
                        securities=["QQQ US 10/16/26 C450 Equity"], n_fields=1)
    assert calls == []
    # an ordinary names approval does not cover options
    gate.main(["approve", "--caller", "X", "--month", gate.month_key(), "--names", "50",
               "--reason", "r", "--confirm", "APPROVE"])
    with pytest.raises(gate.BloombergBudgetRefused, match="option contracts"):
        gate.gated_send(None, send, caller="X",
                        securities=["QQQ US 10/16/26 C450 Equity"], n_fields=1)
    assert calls == []


def test_options_never_recurring(gate, tmp_path):
    key = gate.month_key()
    opt = ["QQQ US 10/16/26 C450 Equity"]
    touch(tmp_path, gate._shift_month(key, 1), opt)
    touch(tmp_path, gate._shift_month(key, 2), opt)
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused):
        gate.gated_send(None, send, caller="X", securities=opt, n_fields=1)


def test_options_approval_confirm_phrase_and_scope(gate, tmp_path):
    key = gate.month_key()
    assert gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "5",
                      "--reason", "r", "--confirm", "APPROVE"]) == 2
    assert gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "5",
                      "--reason", "r", "--confirm", "APPROVE OPTIONS"]) == 0
    opts = [f"QQQ US 10/16/26 C{k} Equity" for k in range(400, 405)]
    calls, send = send_counter()
    # other caller: refused
    with pytest.raises(gate.BloombergBudgetRefused):
        gate.gated_send(None, send, caller="Y", securities=opts, n_fields=1)
    # mixed request: options charged to the options approval, stock to the free allowance
    gate.gated_send(None, send, caller="X", securities=opts + ["QQQ US Equity"], n_fields=1)
    assert calls == [1]
    usage = gate.load_usage(key)
    assert list(usage["options_approvals"].values()) == [5]
    assert usage["free"]["X"] == 1
    # approval used up
    with pytest.raises(gate.BloombergBudgetRefused):
        gate.gated_send(None, send, caller="X",
                        securities=["QQQ US 10/16/26 C999 Equity"], n_fields=1)
    # already-touched contracts are free
    touch(tmp_path, key, opts + ["QQQ US Equity"])
    gate.gated_send(None, send, caller="X", securities=opts, n_fields=1)
    assert calls == [1, 1]


def test_options_monthly_ceiling(gate, tmp_path):
    key = gate.month_key()
    cfg = json.loads((tmp_path / "budget_config.json").read_text())
    cfg["options_monthly_ceiling"] = 10
    (tmp_path / "budget_config.json").write_text(json.dumps(cfg))
    gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "50",
               "--reason", "r", "--confirm", "APPROVE OPTIONS"])
    opts = [f"SPY US 12/18/26 P{k} Equity" for k in range(20)]
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused, match="options ceiling"):
        gate.gated_send(None, send, caller="X", securities=opts, n_fields=1)
    gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "50",
               "--reason", "r", "--override-ceiling", "--confirm", "APPROVE OPTIONS"])
    gate.gated_send(None, send, caller="X", securities=opts, n_fields=1)
    assert calls == [1]


class _FakeBql:
    def __init__(self, expr):
        self.expr = expr

    def asElement(self):
        return self

    def name(self):
        return "sendQuery"

    def hasElement(self, n):
        return n == "expression"

    def getElementAsString(self, n):
        return self.expr


def test_bql_options_query_needs_bql_options_approval(gate, tmp_path):
    key = gate.month_key()
    q = _FakeBql("get(px_last) for(options('SPX Index'))")
    calls, send = send_counter()
    with pytest.raises(gate.BloombergBudgetRefused, match="BQL"):
        gate.gated_send(q, send, caller="X")
    gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "5",
               "--reason", "r", "--confirm", "APPROVE OPTIONS"])
    with pytest.raises(gate.BloombergBudgetRefused, match="BQL"):
        gate.gated_send(q, send, caller="X")
    gate.main(["approve-options", "--caller", "X", "--month", key, "--contracts", "5",
               "--reason", "r", "--bql", "--confirm", "APPROVE OPTIONS"])
    gate.gated_send(q, send, caller="X")
    # plain BQL still passes without any approval
    gate.gated_send(_FakeBql("get(px_last) for(['AAPL US Equity'])"), send, caller="Z")
    assert calls == [1, 1]
