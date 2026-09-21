"""
=============================================================================
SCRIPT NAME: bbg.py
=============================================================================

INPUT FILES:
- None

OUTPUT FILES:
- None (provides reusable Bloomberg session for other scripts)

VERSION: 1.1
LAST UPDATED: 2026-02-06
AUTHOR: Arjun Divecha / OpusBloomberg

DESCRIPTION:
Reusable helper module for Bloomberg API access. Import this into any
analysis script to get a connected Bloomberg session with minimal code.

USAGE FROM THIS REPO:
    from bbg import BBG

    with BBG() as bbg:
        price = bbg.ref("AAPL US Equity", "PX_LAST")

USAGE FROM ANY OTHER REPO:
    import sys
    sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
    from bbg import BBG, bloomberg_setup

    bloomberg_setup()  # Runs connect script, ensures bbcomm is running

    with BBG() as bbg:
        price = bbg.ref("AAPL US Equity", "PX_LAST")

DEPENDENCIES:
- blpapi (installed via conda-forge in .venv)

NOTES:
- Run bloomberg_connect.py first (or call bloomberg_setup()) to set up connection
- VM IP is AUTO-DETECTED (Parallels networking can change between shared/bridged)
- Default port: 8194
- Conda env: /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv
=============================================================================
"""

import blpapi
import json
import subprocess
import socket
import time
from typing import Dict, List, Optional, Union, Any
from datetime import datetime

from quota_guard import (
    BloombergHardStop,
    assert_bloomberg_calls_allowed,
    is_quota_error,
    record_quota_breach,
)

# The budget gate is mandatory: if it cannot be imported, bbg.py must not
# import either. (The old master_ledger import degraded to a no-op on failure;
# a gate that silently disappears is the problem this replaced.)
from budget_gate import BloombergBudgetRefused, gated_send as _gated_send


# =============================================================================
# CONFIGURATION
# =============================================================================

DEFAULT_PORT = 8194
VM_NAME = "Windows 11"


# =============================================================================
# ERRORS + RESPONSE HELPERS
# (robustness: surface quota / field / timeout failures loudly — never silence)
# =============================================================================

class BloombergError(RuntimeError):
    """A Bloomberg request failed. Base class for typed Bloomberg errors."""


class BloombergQuotaError(BloombergError):
    """Quota / capacity / 'request is blocked'. The caller MUST stop and must NOT
    retry — retries deepen the breach (see bloomberg-api-staying-within-limits.md)."""


class BloombergBudgetError(BloombergQuotaError):
    """Our own budget gate (budget_gate.py) refused the request before sending.
    Nothing reached Bloomberg and no hard stop was recorded. Stop; do not retry.
    Subclasses BloombergQuotaError so existing stop-never-retry handlers apply."""


def _is_quota(text) -> bool:
    """Backward-compatible alias for the shared terminal-wide detector."""
    return is_quota_error(text)


def _assert_calls_allowed(service: str = "refdata") -> None:
    try:
        assert_bloomberg_calls_allowed(service)
    except BloombergHardStop as exc:
        raise BloombergQuotaError(str(exc)) from exc


def _raise_quota(operation: str, payload: Any, message: str) -> None:
    incident = record_quota_breach(
        source="OpusBloomberg/bbg.py",
        operation=operation,
        payload=payload,
        context={"message": message},
        service="refdata",
    )
    raise BloombergQuotaError(f"{message}; incident={incident}")


def _check_response_error(msg) -> None:
    """Raise on a request-level responseError. Classifies quota/capacity/blocked
    as BloombergQuotaError (non-retryable) vs a generic BloombergError. Without
    this, a quota breach or blocked request looks identical to 'no data'."""
    if msg.hasElement("responseError"):
        re_el = msg.getElement("responseError")
        parts = []
        for fld in ("category", "subcategory", "code", "message"):
            if re_el.hasElement(fld):
                parts.append(f"{fld}={re_el.getElementAsString(fld)}")
        detail = " ".join(parts) or "unknown responseError"
        try:
            payload = msg.toPy()
        except Exception:
            payload = detail
        if _is_quota(detail) or _is_quota(payload):
            _raise_quota(
                "BLPAPI responseError",
                payload,
                f"Bloomberg quota/capacity hit — STOP, do not retry ({detail})",
            )
        raise BloombergError(f"Bloomberg responseError ({detail})")


def _field_exceptions(sec_elem) -> Dict[str, str]:
    """Map fieldId -> 'CATEGORY: message' for any field-level exceptions on a
    securityData element (bad / unentitled / wrong-type field). A quota marker in
    a field exception raises BloombergQuotaError. Reading this is what stops an
    errored field from being silently returned as None."""
    out: Dict[str, str] = {}
    if sec_elem.hasElement("fieldExceptions"):
        fex = sec_elem.getElement("fieldExceptions")
        for k in range(fex.numValues()):
            fe = fex.getValue(k)
            fid = fe.getElementAsString("fieldId") if fe.hasElement("fieldId") else "?"
            cat = m = ""
            if fe.hasElement("errorInfo"):
                info = fe.getElement("errorInfo")
                cat = info.getElementAsString("category") if info.hasElement("category") else ""
                m = info.getElementAsString("message") if info.hasElement("message") else ""
            detail = f"{cat}: {m}".strip(": ").strip()
            if _is_quota(detail):
                _raise_quota(
                    "BLPAPI field exception",
                    {"field": fid, "detail": detail},
                    f"Bloomberg quota/capacity on field {fid} — STOP ({detail})",
                )
            out[fid] = detail
    return out


# =============================================================================
# AUTO-DETECT VM IP
# =============================================================================

def detect_vm_ip():
    """
    Auto-detect the Windows VM IP address by querying ipconfig via prlctl,
    then testing TCP connectivity on port 8194 for each candidate IP.

    The Parallels VM can be on different subnets depending on its networking
    mode (shared = 10.211.55.x, bridged = 10.0.1.x, etc.). This function
    handles all cases by finding the IP that actually has port 8194 reachable.

    Returns:
        str: The VM IP address that has port 8194 reachable.

    Raises:
        ConnectionError: If no reachable VM IP can be found.
    """
    # Step 1: Get all IPv4 addresses from the VM
    candidate_ips = []
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", "ipconfig"],
            capture_output=True, text=True, timeout=15
        )
        for line in result.stdout.splitlines():
            if "IPv4 Address" in line:
                ip = line.split(":")[-1].strip()
                candidate_ips.append(ip)
    except Exception as e:
        pass  # Will fall through to fallbacks

    # Add historical defaults as fallbacks
    for fallback in ["10.211.55.3", "10.0.1.16"]:
        if fallback not in candidate_ips:
            candidate_ips.append(fallback)

    # Step 2: Test each IP for TCP connectivity on port 8194
    for ip in candidate_ips:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((ip, DEFAULT_PORT))
            s.close()
            return ip
        except Exception:
            continue

    # Step 3: If none worked, try setting up port forwarding on each IP
    for ip in candidate_ips:
        try:
            subprocess.run(
                ["prlctl", "exec", VM_NAME, "cmd.exe", "/c",
                 f"netsh interface portproxy add v4tov4 "
                 f"listenport={DEFAULT_PORT} listenaddress={ip} "
                 f"connectport={DEFAULT_PORT} connectaddress=127.0.0.1"],
                capture_output=True, text=True, timeout=10
            )
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((ip, DEFAULT_PORT))
            s.close()
            return ip
        except Exception:
            continue

    raise ConnectionError(
        f"Cannot reach Bloomberg on any VM IP (tried: {candidate_ips}). "
        "Is Bloomberg Terminal running? Is bbcomm.exe started? "
        "Run: bloomberg_setup() or bloomberg_connect.py"
    )


# =============================================================================
# BBG CLASS — MAIN INTERFACE
# =============================================================================


def _safe_scalar_str(elem):
    """String value of a scalar element, or None when it is EMPTY.

    blpapi raises IndexOutOfRangeException on getValueAsString() for an empty
    scalar (numValues()==0) -- e.g. a dividend row whose 'Payable Date' is
    blank. Same gotcha as FieldInfoRequest's categoryName (lessons.md,
    2026-08-08). Empty means NULL, never an exception and never a fake value.
    """
    try:
        if elem.isNull() or elem.numValues() == 0:
            return None
    except Exception:
        pass
    try:
        return elem.getValueAsString()
    except Exception:
        return None

class BBG:
    """
    Bloomberg API helper class. Manages session lifecycle and provides
    simple methods for common data requests.
    
    Usage as context manager (recommended):
        with BBG() as bbg:
            data = bbg.ref("AAPL US Equity", "PX_LAST")
    
    Usage without context manager:
        bbg = BBG()
        bbg.connect()
        data = bbg.ref("AAPL US Equity", "PX_LAST")
        bbg.disconnect()
    """

    def __init__(self, host: str = None, port: int = DEFAULT_PORT):
        """
        Initialize BBG helper.

        Args:
            host: Bloomberg server host (Windows VM IP). If None (default),
                  auto-detects the VM IP via Parallels. Pass an explicit IP
                  to skip detection.
            port: Bloomberg server port (default 8194)
        """
        _assert_calls_allowed()
        self.host = host if host is not None else detect_vm_ip()
        self.port = port
        self.session = None
        self._service = None
        self._bql_svc = None

    # =========================================================================
    # CONNECTION MANAGEMENT
    # =========================================================================

    def connect(self):
        """
        Start a Bloomberg session and open the reference data service.
        
        Raises:
            ConnectionError: If session cannot be started or service opened.
        """
        _assert_calls_allowed()
        opts = blpapi.SessionOptions()
        opts.setServerHost(self.host)
        opts.setServerPort(self.port)

        self.session = blpapi.Session(opts)
        # bbg.py checks every response for quota errors itself (_drain), so the
        # blpapi hook's own scan skips sessions carrying this marker.
        self.session._opus_bbg_managed = True

        if not self.session.start():
            raise ConnectionError(
                f"Failed to start Bloomberg session at {self.host}:{self.port}. "
                "Is Bloomberg Terminal running? Did you run bloomberg_connect.py?"
            )

        if not self.session.openService("//blp/refdata"):
            self.session.stop()
            raise ConnectionError("Failed to open //blp/refdata service.")

        self._service = self.session.getService("//blp/refdata")

    def disconnect(self):
        """Stop the Bloomberg session and clean up."""
        if self.session:
            self.session.stop()
            self.session = None
            self._service = None
            self._bql_svc = None

    def __enter__(self):
        """Context manager entry — connects automatically."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit — disconnects automatically."""
        self.disconnect()
        return False

    # =========================================================================
    # RESPONSE PUMP (shared by all data methods)
    # =========================================================================

    def _drain(self, timeout_total: int = 60):
        """
        Yield response messages until the final RESPONSE, bounded by a wall-clock
        deadline. Robustness guarantees for every caller:
          - never hangs forever: raises TimeoutError if no RESPONSE arrives within
            timeout_total seconds (e.g. Terminal logged out / bbcomm died mid-request);
          - handles Event.TIMEOUT explicitly instead of spinning silently;
          - raises BloombergQuotaError / BloombergError on a request-level
            responseError, so quota/capacity/blocked never masquerades as empty data.
        """
        deadline = time.monotonic() + timeout_total
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(
                    f"Bloomberg request exceeded {timeout_total}s with no RESPONSE "
                    "(Terminal logged out, bbcomm died, or network drop?)"
                )
            event = self.session.nextEvent(2000)
            if event.eventType() == blpapi.Event.TIMEOUT:
                continue
            for msg in event:
                _check_response_error(msg)
                yield msg
            if event.eventType() == blpapi.Event.RESPONSE:
                return

    def _send_request(self, request, service: str = "refdata") -> None:
        """Send through the budget gate (budget_gate.py).

        The gate checks the hard stop, the daily hit ceiling, the monthly
        unique-security ceiling and the caller's allowance/approvals, records
        the request in the MASTER LEDGER (master_ledger.py), and only then
        sends. A refusal raises BloombergBudgetError; nothing is sent.
        """
        _assert_calls_allowed(service)
        try:
            _gated_send(request, lambda: self.session.sendRequest(request))
        except BloombergBudgetRefused as exc:
            raise BloombergBudgetError(str(exc)) from exc

    # =========================================================================
    # REFERENCE DATA (current/snapshot values)
    # =========================================================================

    def ref(self, security: str, fields: Union[str, List[str]]) -> Dict[str, Any]:
        """
        Get current reference data for a single security.
        
        Args:
            security: Bloomberg ticker (e.g., "AAPL US Equity")
            fields: Single field or list of fields (e.g., "PX_LAST" or
                    ["PX_LAST", "NAME", "CUR_MKT_CAP"])
        
        Returns:
            dict: {field_name: value} for each requested field.
        
        Example:
            data = bbg.ref("AAPL US Equity", ["PX_LAST", "NAME"])
            # Returns: {"PX_LAST": "275.91", "NAME": "APPLE INC"}
        """
        if isinstance(fields, str):
            fields = [fields]

        result = self.ref_batch([security], fields)
        return result.get(security, {})

    def ref_batch(self, securities: List[str],
                  fields: Union[str, List[str]]) -> Dict[str, Dict[str, Any]]:
        """
        Get current reference data for multiple securities at once.
        
        Args:
            securities: List of Bloomberg tickers
            fields: Single field or list of fields
        
        Returns:
            dict: {ticker: {field: value}} nested dictionary.
        
        Example:
            data = bbg.ref_batch(
                ["AAPL US Equity", "MSFT US Equity"],
                ["PX_LAST", "NAME"]
            )
        """
        _assert_calls_allowed()
        if isinstance(fields, str):
            fields = [fields]

        request = self._service.createRequest("ReferenceDataRequest")

        for sec in securities:
            request.getElement("securities").appendValue(sec)
        for field in fields:
            request.getElement("fields").appendValue(field)

        self._send_request(request)

        results = {}
        for msg in self._drain(timeout_total=60):
            if not msg.hasElement("securityData"):
                continue
            sd = msg.getElement("securityData")
            for i in range(sd.numValues()):
                sec = sd.getValue(i)
                sec_name = sec.getElementAsString("security")

                # securityError -> {"error": ...} (batch contract: one bad
                # ticker must not kill the batch).
                if sec.hasElement("securityError"):
                    err = sec.getElement("securityError")
                    results[sec_name] = {"error": err.getElementAsString("message")}
                    continue

                fex = _field_exceptions(sec)  # raises on field-level quota
                fd = sec.getElement("fieldData") if sec.hasElement("fieldData") else None
                data = {}
                for field in fields:
                    if fd is not None and fd.hasElement(field):
                        val = fd.getElementAsString(field)
                        if _is_quota(val):
                            _raise_quota(
                                "BLPAPI reference field value",
                                {"security": sec_name, "field": field, "value": val},
                                f"Bloomberg quota/capacity in {sec_name}.{field}="
                                f"'{val}' — STOP, do not retry",
                            )
                        data[field] = val
                    elif field in fex:
                        # A genuine field error — surface it, do NOT silently None it.
                        data[field] = {"error": fex[field]}
                    else:
                        data[field] = None
                results[sec_name] = data

        return results

    # =========================================================================
    # HISTORICAL DATA (time series)
    # =========================================================================

    def hist(self, security: str, fields: Union[str, List[str]],
             start_date: str, end_date: str,
             periodicity: str = "DAILY",
             currency: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get historical time series data for a single security.
        
        Args:
            security: Bloomberg ticker (e.g., "AAPL US Equity")
            fields: Single field or list (e.g., "PX_LAST" or ["PX_LAST", "VOLUME"])
            start_date: Start date in YYYYMMDD format (e.g., "20250101")
            end_date: End date in YYYYMMDD format (e.g., "20260101")
            periodicity: "DAILY", "WEEKLY", "MONTHLY", "QUARTERLY", "YEARLY"
        
        Returns:
            list of dicts: [{"date": "2025-01-02", "PX_LAST": "150.00"}, ...]
        
        Example:
            history = bbg.hist("AAPL US Equity", "PX_LAST", "20250101", "20260101")
        """
        _assert_calls_allowed()
        if isinstance(fields, str):
            fields = [fields]

        request = self._service.createRequest("HistoricalDataRequest")
        request.getElement("securities").appendValue(security)
        for field in fields:
            request.getElement("fields").appendValue(field)
        request.set("startDate", start_date)
        request.set("endDate", end_date)
        request.set("periodicitySelection", periodicity)
        if currency:
            request.set("currency", currency)

        self._send_request(request)

        results = []
        for msg in self._drain(timeout_total=60):
            if not msg.hasElement("securityData"):
                continue
            sec_data = msg.getElement("securityData")

            if sec_data.hasElement("securityError"):
                err = sec_data.getElement("securityError")
                raise ValueError(
                    f"Security error for {security}: "
                    f"{err.getElementAsString('message')}"
                )

            fex = _field_exceptions(sec_data)  # raises on field-level quota
            if fex:
                # Single-security hist: a bad field is a hard error, not a silent gap.
                raise ValueError(f"Field error(s) for {security}: {fex}")

            if sec_data.hasElement("fieldData"):
                fd_array = sec_data.getElement("fieldData")
                for i in range(fd_array.numValues()):
                    fd = fd_array.getValue(i)
                    point = {}
                    if fd.hasElement("date"):
                        point["date"] = fd.getElementAsString("date")
                    for field in fields:
                        if fd.hasElement(field):
                            point[field] = fd.getElementAsString(field)
                    results.append(point)

        return results

    def hist_batch(self, securities: List[str], field: str,
                   start_date: str, end_date: str,
                   periodicity: str = "DAILY",
                   currency: Optional[str] = None,
                   calendar_fill: bool = False) -> Dict[str, List[Dict[str, Any]]]:
        """
        Batched historical pull: ONE HistoricalDataRequest for MANY securities
        (one field). Mirrors how the Bloomberg Excel BDH add-in batches — N
        securities cost one round-trip instead of N, so a 34-ticker sheet is one
        request, not 34.

        Returns: {security: [{"date": "YYYY-MM-DD", field: "value"}, ...], ...}
        Missing/errored securities map to an empty list.
        """
        _assert_calls_allowed()
        request = self._service.createRequest("HistoricalDataRequest")
        for sec in securities:
            request.getElement("securities").appendValue(sec)
        request.getElement("fields").appendValue(field)
        request.set("startDate", start_date)
        request.set("endDate", end_date)
        request.set("periodicitySelection", periodicity)
        if currency:
            request.set("currency", currency)
        if calendar_fill:
            # Match Excel BDH(..., Per=D): emit EVERY calendar day, carrying the
            # previous value over weekends/holidays (vs the API default of
            # active trading days only).
            request.set("nonTradingDayFillOption", "ALL_CALENDAR_DAYS")
            request.set("nonTradingDayFillMethod", "PREVIOUS_VALUE")

        self._send_request(request)
        results: Dict[str, List[Dict[str, Any]]] = {s: [] for s in securities}
        for msg in self._drain(timeout_total=90):
            if not msg.hasElement("securityData"):
                continue
            sd = msg.getElement("securityData")
            sec = sd.getElementAsString("security")
            if sd.hasElement("securityError"):
                continue  # batch contract: one bad ticker -> empty list, not fatal
            if sd.hasElement("fieldData"):
                fd_array = sd.getElement("fieldData")
                out = results.setdefault(sec, [])
                for i in range(fd_array.numValues()):
                    fd = fd_array.getValue(i)
                    point = {}
                    if fd.hasElement("date"):
                        point["date"] = fd.getElementAsString("date")
                    if fd.hasElement(field):
                        point[field] = fd.getElementAsString(field)
                    out.append(point)
        return results

    def hist_batch_multi(
        self,
        securities: List[str],
        fields: Union[str, List[str]],
        start_date: str,
        end_date: str,
        periodicity: str = "DAILY",
        periodicity_adjustment: Optional[str] = None,
        overrides: Optional[Dict[str, str]] = None,
        currency: Optional[str] = None,
        calendar_fill: bool = False,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Pull multiple historical fields for multiple securities in one call.

        This is the Desktop API equivalent of a multi-security, multi-field BDH
        request. It supports fiscal-period adjustment and Bloomberg fundamental
        overrides such as ``FUND_PER``, ``FA_FILING_STATUS``, and
        ``FUNDAMENTAL_PUBLIC_DATE``.

        A bad security maps to an empty list. A bad field is a request-contract
        failure and is raised so a large research build cannot silently omit an
        invalid or unentitled field.
        """
        _assert_calls_allowed()
        if isinstance(fields, str):
            fields = [fields]
        if not securities:
            return {}
        if not fields:
            raise ValueError("At least one Bloomberg field is required")

        request = self._service.createRequest("HistoricalDataRequest")
        for security in securities:
            request.getElement("securities").appendValue(security)
        for field in fields:
            request.getElement("fields").appendValue(field)
        request.set("startDate", start_date)
        request.set("endDate", end_date)
        request.set("periodicitySelection", periodicity)
        if periodicity_adjustment:
            request.set("periodicityAdjustment", periodicity_adjustment)
        if currency:
            request.set("currency", currency)
        if calendar_fill:
            request.set("nonTradingDayFillOption", "ALL_CALENDAR_DAYS")
            request.set("nonTradingDayFillMethod", "PREVIOUS_VALUE")
        if overrides:
            override_elements = request.getElement("overrides")
            for field_id, value in overrides.items():
                override = override_elements.appendElement()
                override.setElement("fieldId", field_id)
                override.setElement("value", str(value))

        self._send_request(request)
        results: Dict[str, List[Dict[str, Any]]] = {
            security: [] for security in securities
        }
        for msg in self._drain(timeout_total=180):
            if not msg.hasElement("securityData"):
                continue
            security_data = msg.getElement("securityData")
            security = security_data.getElementAsString("security")
            if security_data.hasElement("securityError"):
                continue
            exceptions = _field_exceptions(security_data)
            if exceptions:
                raise BloombergError(
                    f"Historical field error(s) for {security}: {exceptions}"
                )
            if not security_data.hasElement("fieldData"):
                continue
            field_data = security_data.getElement("fieldData")
            output = results.setdefault(security, [])
            for index in range(field_data.numValues()):
                row_element = field_data.getValue(index)
                row: Dict[str, Any] = {}
                if row_element.hasElement("date"):
                    row["date"] = row_element.getElementAsString("date")
                for field in fields:
                    if not row_element.hasElement(field):
                        continue
                    value = row_element.getElementAsString(field)
                    if _is_quota(value):
                        _raise_quota(
                            "BLPAPI historical field value",
                            {"security": security, "field": field, "value": value},
                            f"Bloomberg quota/capacity in {security}.{field}="
                            f"'{value}' — STOP, do not retry",
                        )
                    row[field] = value
                output.append(row)
        return results

    # =========================================================================
    # BULK DATA (tabular / array results — BDS)
    # =========================================================================

    def bds(self, security: str, field: str,
            overrides: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """
        Get bulk data (BDS) for a single security and field.

        BDS returns tabular data — e.g., WIRP expectations, ECFC survey rows,
        debt maturity schedules. Each row in the result is a dict of sub-field
        names to values.

        Args:
            security: Bloomberg ticker (e.g., "FDTR Index")
            field: Bulk field name (e.g., "ECO_FUTURE_RELEASE_DT")
            overrides: Optional dict of override name→value pairs
                       (e.g., {"FORECAST_PERIOD": "2026"})

        Returns:
            list of dicts: [{sub_field: value, ...}, ...] for each row.

        Example:
            rows = bbg.bds("FDTR Index", "OIS_MEETING_DATES")
        """
        _assert_calls_allowed()
        request = self._service.createRequest("ReferenceDataRequest")
        request.getElement("securities").appendValue(security)
        request.getElement("fields").appendValue(field)

        if overrides:
            ovrd_elem = request.getElement("overrides")
            for k, v in overrides.items():
                ovrd = ovrd_elem.appendElement()
                ovrd.setElement("fieldId", k)
                ovrd.setElement("value", str(v))

        self._send_request(request)

        results: List[Dict[str, Any]] = []
        for msg in self._drain(timeout_total=90):
            if not msg.hasElement("securityData"):
                continue
            sd = msg.getElement("securityData")
            for i in range(sd.numValues()):
                sec = sd.getValue(i)

                if sec.hasElement("securityError"):
                    err = sec.getElement("securityError")
                    raise ValueError(
                        f"Security error for {security}: "
                        f"{err.getElementAsString('message')}"
                    )

                fex = _field_exceptions(sec)  # raises on field-level quota
                if field in fex:
                    raise ValueError(
                        f"Field error for {security}.{field}: {fex[field]}")

                if sec.hasElement("fieldData"):
                    fd = sec.getElement("fieldData")
                    if fd.hasElement(field):
                        bulk = fd.getElement(field)
                        for j in range(bulk.numValues()):
                            row_elem = bulk.getValue(j)
                            row = {}
                            for k in range(row_elem.numElements()):
                                elem = row_elem.getElement(k)
                                # blpapi.Name is hashable but is not JSON/Parquet friendly;
                                # normalize every bulk-data column to a plain string.
                                # Empty scalars (blank 'Payable Date' etc.) are None.
                                row[str(elem.name())] = _safe_scalar_str(elem)
                            results.append(row)

        return results

    def bds_batch(
        self,
        securities: List[str],
        field: str,
        overrides: Optional[Dict[str, str]] = None,
        lenient: bool = False,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get one bulk field for many securities in one ReferenceDataRequest.

        Missing or invalid securities map to an empty list; a field-contract
        failure raises. This is intended for large, prepaid universes where the
        hit count is unchanged but batching removes thousands of round trips.

        lenient=True maps a PER-SECURITY field exception (e.g. "BAD_FLD: Field
        not applicable to security" on a delisted shell) to an empty list for
        that security instead of raising for the whole batch. Use it when
        absence is data: in a survivorship-corrected universe every ~100-name
        batch contains a security for which an event field is "not applicable",
        and the strict default silently zeroes entire pulls (2026-08-09,
        DVD_HIST_ALL x 3,137). The strict default is unchanged for callers that
        need a contract failure to be loud.
        """
        _assert_calls_allowed()
        request = self._service.createRequest("ReferenceDataRequest")
        for security in securities:
            request.getElement("securities").appendValue(security)
        request.getElement("fields").appendValue(field)
        if overrides:
            override_elements = request.getElement("overrides")
            for field_id, value in overrides.items():
                override = override_elements.appendElement()
                override.setElement("fieldId", field_id)
                override.setElement("value", str(value))
        self._send_request(request)

        results: Dict[str, List[Dict[str, Any]]] = {
            security: [] for security in securities
        }
        for msg in self._drain(timeout_total=180):
            if not msg.hasElement("securityData"):
                continue
            security_array = msg.getElement("securityData")
            for index in range(security_array.numValues()):
                security_data = security_array.getValue(index)
                security = security_data.getElementAsString("security")
                if security_data.hasElement("securityError"):
                    continue
                exceptions = _field_exceptions(security_data)
                if field in exceptions:
                    if lenient:
                        results.setdefault(security, [])
                        continue
                    raise BloombergError(
                        f"Bulk field error for {security}.{field}: {exceptions[field]}"
                    )
                if not security_data.hasElement("fieldData"):
                    continue
                field_data = security_data.getElement("fieldData")
                if not field_data.hasElement(field):
                    continue
                bulk = field_data.getElement(field)
                rows = results.setdefault(security, [])
                for row_index in range(bulk.numValues()):
                    row_element = bulk.getValue(row_index)
                    row: Dict[str, Any] = {}
                    for column_index in range(row_element.numElements()):
                        element = row_element.getElement(column_index)
                        row[str(element.name())] = _safe_scalar_str(element)
                    rows.append(row)
        return results

    # =========================================================================
    # INTRADAY BARS
    # =========================================================================

    def bdib(self, security: str,
             start_datetime: Union[str, datetime],
             end_datetime: Union[str, datetime],
             event_type: str = "TRADE",
             interval: int = 1,
             gap_fill_initial_bar: bool = False) -> List[Dict[str, Any]]:
        """
        Get intraday bars (the Excel BDIB equivalent) for a single security.

        Args:
            security: Bloomberg ticker (e.g., "SPY US Equity")
            start_datetime: "YYYY-MM-DD HH:MM:SS" string or datetime. **UTC.**
            end_datetime:   "YYYY-MM-DD HH:MM:SS" string or datetime. **UTC.**
            event_type: "TRADE" (default), "BID", "ASK", "BID_BEST", "ASK_BEST",
                        "BEST_BID", "BEST_ASK"
            interval: bar width in MINUTES, 1-1440 (1440 = one daily bar)
            gap_fill_initial_bar: emit a synthetic first bar when the window
                        opens mid-session instead of starting at the first tick

        Returns:
            list of dicts, one per bar, keyed by whatever the response carries —
            typically time, open, high, low, close, volume, numEvents, value.
            Empty list means Bloomberg returned no bars (outside the retention
            window, non-trading period, or an event type this security lacks).

        Example:
            bars = bbg.bdib("SPY US Equity",
                            "2026-08-07 13:30:00", "2026-08-07 20:00:00",
                            interval=5)

        NOTES — read before using:
        - **Times are UTC**, not exchange local and not Pacific. A US cash-equity
          session is roughly 13:30-20:00 UTC in summer. Passing local times
          silently returns the wrong window or nothing at all.
        - **Intraday history is shallow.** Bloomberg retains only a limited
          trailing window of intraday bars (order of months, shorter than daily
          history and shorter still for tick-derived event types). An empty
          result for an old date is retention, not a bug.
        - Quota: one IntradayBarRequest covers one security. It is NOT the cheap
          `hist` case where a long date range costs one hit — treat a sweep of
          many securities or many windows as an expensive batch and budget it
          like a ref-loop (see limits.md).
        """
        _assert_calls_allowed()

        def _to_dt(v, label):
            if isinstance(v, datetime):
                return v
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
                        "%Y-%m-%d %H:%M", "%Y%m%d %H:%M:%S"):
                try:
                    return datetime.strptime(v, fmt)
                except ValueError:
                    continue
            raise ValueError(
                f"{label} must be a datetime or 'YYYY-MM-DD HH:MM:SS' (UTC); got {v!r}"
            )

        if not 1 <= int(interval) <= 1440:
            raise ValueError(f"interval must be 1-1440 minutes, got {interval}")

        request = self._service.createRequest("IntradayBarRequest")
        request.set("security", security)
        request.set("eventType", event_type)
        request.set("interval", int(interval))
        request.set("startDateTime", _to_dt(start_datetime, "start_datetime"))
        request.set("endDateTime", _to_dt(end_datetime, "end_datetime"))
        if gap_fill_initial_bar:
            request.set("gapFillInitialBar", True)

        self._send_request(request)

        results: List[Dict[str, Any]] = []
        for msg in self._drain(timeout_total=90):
            if not msg.hasElement("barData"):
                continue
            bar_data = msg.getElement("barData")
            if not bar_data.hasElement("barTickData"):
                continue
            ticks = bar_data.getElement("barTickData")
            for i in range(ticks.numValues()):
                bar_elem = ticks.getValue(i)
                bar = {}
                for k in range(bar_elem.numElements()):
                    elem = bar_elem.getElement(k)
                    bar[str(elem.name())] = _safe_scalar_str(elem)
                results.append(bar)

        return results

    # =========================================================================
    # ENTITLEMENT DIAGNOSTIC (local — sends no request, costs no quota)
    # =========================================================================

    # =========================================================================
    # BQL (//blp/bqlsvc) -- added 2026-09-21
    # =========================================================================
    # Before this, nine scripts across seven repos opened their own raw
    # blpapi sessions to reach BQL because BBG had no BQL method, and the
    # scheduled ASADO sovereign-ratings job sent BQL with no hard-stop check
    # at all. Use these instead of a raw session.

    def _bql_service(self):
        if getattr(self, "_bql_svc", None) is None:
            if self.session is None:
                raise ConnectionError("Not connected. Call connect() or use BBG() as a context manager.")
            if not self.session.openService("//blp/bqlsvc"):
                raise ConnectionError("Failed to open //blp/bqlsvc service.")
            self._bql_svc = self.session.getService("//blp/bqlsvc")
        return self._bql_svc

    @staticmethod
    def _bql_payload(msg) -> Optional[Dict[str, Any]]:
        """The BQL answer is a scalar 'result' message whose VALUE is a JSON
        string (commit 56db3a1). Fall back to toPy() for other shapes."""
        try:
            return json.loads(msg.asElement().getValueAsString())
        except Exception:  # noqa: BLE001
            pass
        try:
            py = msg.toPy()
        except Exception:  # noqa: BLE001
            return None
        if isinstance(py, str):
            try:
                return json.loads(py)
            except ValueError:
                return None
        if isinstance(py, dict):
            inner = py.get("result", py)
            if isinstance(inner, str):
                try:
                    return json.loads(inner)
                except ValueError:
                    return None
            return inner if isinstance(inner, dict) else None
        return None

    def bql(self, expression: str, timeout_total: int = 300) -> Dict[str, Any]:
        """Run one BQL query and return the parsed result dict
        (``{"results": {field: {"idColumn", "valuesColumn", "secondaryColumns"}},
        "responseExceptions": [...]}``).

        Goes through the budget gate and the BQL-scoped hard stop like every
        other request. Uses the EXCEL appName unlock -- without it Bloomberg
        answers with a misleading "User not authorized to use BQL".
        Raises BloombergQuotaError on a capacity marker (and records the hard
        stop), BloombergError on any other responseExceptions entry, and
        TimeoutError if no final RESPONSE arrives within timeout_total seconds.
        """
        svc = self._bql_service()
        request = svc.createRequest("sendQuery")
        request.set("expression", expression)
        try:
            request.getElement("clientContext").setElement("appName", "EXCEL")
        except blpapi.NotFoundException:
            pass
        self._send_request(request, service="bql")

        result: Dict[str, Any] = {}
        deadline = time.monotonic() + timeout_total
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(f"BQL request exceeded {timeout_total}s: {expression[:80]}")
            event = self.session.nextEvent(2000)
            if event.eventType() == blpapi.Event.TIMEOUT:
                continue
            for msg in event:
                payload = self._bql_payload(msg)
                if payload is None:
                    try:
                        payload = msg.toPy()
                    except Exception:  # noqa: BLE001
                        payload = str(msg)
                if is_quota_error(payload):
                    incident = record_quota_breach(
                        source="OpusBloomberg/bbg.py",
                        operation="BQL response",
                        payload=payload,
                        context={"expression": expression[:500]},
                        service="bql",
                    )
                    raise BloombergQuotaError(
                        f"BQL quota/capacity marker -- STOP, do not retry; incident={incident}")
                if isinstance(payload, dict) and ("results" in payload or "responseExceptions" in payload):
                    result = payload
            if event.eventType() == blpapi.Event.RESPONSE:
                break

        errors = [str(e.get("message", e)) if isinstance(e, dict) else str(e)
                  for e in (result.get("responseExceptions") or [])]
        if errors:
            raise BloombergError("BQL error: " + " | ".join(errors))
        return result

    @staticmethod
    def bql_tables(result: Dict[str, Any]) -> Dict[str, Any]:
        """One pandas DataFrame per requested field: columns ID, <field>, plus
        any secondary columns (DATE, CURRENCY, ...). Values are as Bloomberg
        returned them; callers convert types."""
        import pandas as pd  # local: bbg.py stays importable without pandas
        tables = {}
        for field, block in (result.get("results") or {}).items():
            data = {"ID": (block.get("idColumn") or {}).get("values", []),
                    field: (block.get("valuesColumn") or {}).get("values", [])}
            for sec in block.get("secondaryColumns") or []:
                if sec.get("name"):
                    data[sec["name"]] = sec.get("values", [])
            tables[field] = pd.DataFrame(data)
        return tables

    def bql_frame(self, expression: str, timeout_total: int = 300):
        """bql() then bql_tables(): {field: DataFrame}."""
        return self.bql_tables(self.bql(expression, timeout_total=timeout_total))

    def entitlements(self, eids: Optional[List[int]] = None,
                     service_uri: str = "//blp/refdata") -> Dict[str, Any]:
        """
        Report what this session is entitled to, BEFORE a pull fails ambiguously.

        This is a local blpapi call — no request is sent to Bloomberg, so it
        costs no daily hits and touches no securities.

        Args:
            eids: Entitlement IDs to check. If None, only seat type and identity
                  validity are reported (no per-EID check is performed).
            service_uri: Service to check against (default "//blp/refdata").
                         Opened on demand if it is not already open.

        Returns:
            dict with keys:
              service        — the URI checked
              seat_type      — "BPS" / "NONBPS" / "INVALID_SEAT" / "UNKNOWN"
              identity_valid — bool
              eids_checked   — the list passed in (empty if none)
              applies        — False on a DAPI seat, where EID checks are
                               meaningless (see below); True otherwise
              entitled       — True/False, or None when the check does not apply,
                               no EIDs were supplied, or it could not be performed
              failed_eids    — EIDs the identity is NOT authorized for
              note / error   — present only when relevant

        Example:
            with BBG() as bbg:
                print(bbg.entitlements())               # seat type only
                print(bbg.entitlements(eids=[35009]))   # check a specific EID

        ⚠️ WHAT THIS IS WORTH ON ARJUN'S SEAT (verified live 2026-08-09):
        very little. Desktop API has no authorization step — entitlements ride
        on the logged-in Terminal user — so the default identity reports
        seat_type INVALID_SEAT and fails every EID check while data requests in
        the SAME session succeed normally. The method therefore returns
        `applies: False` and refuses to render a misleading True/False. It is
        useful as a session/seat diagnostic and would become meaningful on a
        SAPI/B-PIPE connection with a real authorization request. **The
        authoritative availability test remains a 1-security `ref()` call.**
        """
        out: Dict[str, Any] = {
            "service": service_uri,
            "seat_type": "UNKNOWN",
            "identity_valid": False,
            "eids_checked": list(eids or []),
            "entitled": None,
            "failed_eids": [],
        }
        if self.session is None:
            out["error"] = "no active session — call connect() or use `with BBG() as bbg:`"
            return out

        try:
            if not self.session.openService(service_uri):
                out["error"] = f"could not open {service_uri}"
                return out
            service = self.session.getService(service_uri)

            identity = self.session.createIdentity()
            out["identity_valid"] = bool(identity.isValid())

            seat_names = {
                getattr(blpapi.Identity, "BPS", object()): "BPS",
                getattr(blpapi.Identity, "NONBPS", object()): "NONBPS",
                getattr(blpapi.Identity, "INVALID_SEAT", object()): "INVALID_SEAT",
            }
            try:
                out["seat_type"] = seat_names.get(identity.getSeatType(), "UNKNOWN")
            except Exception:
                pass

            # VERIFIED 2026-08-09 on Arjun's seat: a DAPI default identity reports
            # seat_type INVALID_SEAT and fails every EID check WHILE DATA FLOWS
            # NORMALLY in the same session (AAPL priced fine). There is no
            # authorization step on Desktop API, so per-EID answers are not
            # meaningful here. Returning False would read as a real negative
            # finding; report "does not apply" instead of a misleading value.
            if out["seat_type"] == "INVALID_SEAT":
                out["applies"] = False
                out["note"] = (
                    "Desktop API (DAPI) seat: entitlements ride on the logged-in "
                    "Terminal user and there is no authorization step, so per-EID "
                    "checks do not apply. This says NOTHING about whether data is "
                    "available — test that with a 1-security ref() call."
                )
            elif eids:
                out["applies"] = True
                out["entitled"] = bool(identity.hasEntitlements(service, list(eids)))
                try:
                    failed = identity.getFailedEntitlements(service, list(eids))
                    # blpapi returns (bool, [eids]) in some versions, a list in others
                    if isinstance(failed, tuple) and len(failed) == 2:
                        out["failed_eids"] = [int(x) for x in failed[1]]
                    elif failed:
                        out["failed_eids"] = [int(x) for x in failed]
                except Exception:
                    if out["entitled"] is False:
                        out["failed_eids"] = list(eids)
            else:
                out["applies"] = True
        except BloombergQuotaError:
            raise
        except Exception as e:
            out["error"] = repr(e)

        return out

    # =========================================================================
    # CONVENIENCE: QUICK STATUS CHECK
    # =========================================================================

    def ping(self) -> bool:
        """
        Quick test that the Bloomberg connection is alive.
        Pulls AAPL last price as a health check.
        
        Returns:
            bool: True if data was received, False otherwise.
        """
        try:
            data = self.ref("AAPL US Equity", "PX_LAST")
            return "PX_LAST" in data and data["PX_LAST"] is not None
        except BloombergQuotaError:
            raise
        except Exception:
            return False


# =============================================================================
# BLOOMBERG SETUP — call from any repo to ensure connection is ready
# =============================================================================

OPUS_BLOOMBERG_DIR = "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg"

def bloomberg_setup(verbose=True):
    """
    One-liner to set up Bloomberg connection from any repo.
    Runs the full connection script (bbcomm, port forwarding, firewall, test).
    
    Call this once at the start of your script before creating BBG() sessions.
    If the connection is already set up, this completes in ~2 seconds.
    
    Args:
        verbose: If True, print connection status to console.
    
    Returns:
        str: VM IP address if successful.
    
    Raises:
        RuntimeError: If connection setup fails.
    
    Example:
        import sys
        sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
        from bbg import BBG, bloomberg_setup
        
        bloomberg_setup()
        with BBG() as bbg:
            data = bbg.ref("AAPL US Equity", "PX_LAST")
    """
    _assert_calls_allowed()
    import sys
    if OPUS_BLOOMBERG_DIR not in sys.path:
        sys.path.insert(0, OPUS_BLOOMBERG_DIR)

    from bloomberg_connect import connect
    result = connect(verbose=verbose)
    if not result:
        # Documented gotcha: the Step-7 test pull occasionally times out on the
        # FIRST attempt even when the connection is fine. Retry exactly once
        # (bounded — never loop) before declaring the connection down.
        if verbose:
            print("Bloomberg setup attempt 1 failed; retrying once...")
        time.sleep(3)
        result = connect(verbose=verbose)
    if not result:
        raise RuntimeError(
            "Bloomberg connection setup failed after 2 attempts. "
            "Is Bloomberg Terminal running and logged in on Windows in Parallels?"
        )
    return result


# =============================================================================
# QUICK TEST (run this file directly to verify connection)
# =============================================================================

if __name__ == "__main__":
    print("Testing BBG helper module...")
    print(f"Auto-detecting VM IP...")

    try:
        with BBG() as bbg:
            # Test 1: Single reference data
            print("\n--- Test 1: Single ticker reference data ---")
            data = bbg.ref("AAPL US Equity", ["PX_LAST", "NAME", "CUR_MKT_CAP"])
            for field, value in data.items():
                print(f"  {field}: {value}")

            # Test 2: Batch reference data
            print("\n--- Test 2: Batch reference data ---")
            batch = bbg.ref_batch(
                ["AAPL US Equity", "MSFT US Equity", "GOOGL US Equity"],
                ["PX_LAST", "NAME"]
            )
            for ticker, fields in batch.items():
                print(f"  {ticker}:")
                for f, v in fields.items():
                    print(f"    {f}: {v}")

            # Test 3: Historical data (last 5 trading days)
            print("\n--- Test 3: Historical data (last 5 days) ---")
            end = datetime.now().strftime("%Y%m%d")
            start = "20260201"  # recent days
            hist = bbg.hist("AAPL US Equity", "PX_LAST", start, end)
            for point in hist[-5:]:
                print(f"  {point.get('date', 'N/A')}: ${point.get('PX_LAST', 'N/A')}")

            # Test 4: Ping
            print(f"\n--- Ping: {bbg.ping()} ---")

        print("\nAll tests passed!")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
