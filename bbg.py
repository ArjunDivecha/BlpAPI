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
import subprocess
import socket
import time
from typing import Dict, List, Optional, Union, Any
from datetime import datetime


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


# Substrings (lowercased) that mean "stop, do not retry".
_QUOTA_MARKERS = (
    "daily capacity", "bql compute capacity", "compute capacity",
    "#n/a limit", "n/a limit", "mth lmt", "monthly limit",
    "request is blocked", "request blocked", "not authorized to",
    "-4001", "-4002", "-3001",
)


def _is_quota(text) -> bool:
    t = str(text or "").lower()
    return any(m in t for m in _QUOTA_MARKERS)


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
        if _is_quota(detail):
            raise BloombergQuotaError(
                f"Bloomberg quota/capacity hit — STOP, do not retry ({detail})")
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
                raise BloombergQuotaError(
                    f"Bloomberg quota/capacity on field {fid} — STOP ({detail})")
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
        self.host = host if host is not None else detect_vm_ip()
        self.port = port
        self.session = None
        self._service = None

    # =========================================================================
    # CONNECTION MANAGEMENT
    # =========================================================================

    def connect(self):
        """
        Start a Bloomberg session and open the reference data service.
        
        Raises:
            ConnectionError: If session cannot be started or service opened.
        """
        opts = blpapi.SessionOptions()
        opts.setServerHost(self.host)
        opts.setServerPort(self.port)

        self.session = blpapi.Session(opts)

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
        if isinstance(fields, str):
            fields = [fields]

        request = self._service.createRequest("ReferenceDataRequest")

        for sec in securities:
            request.getElement("securities").appendValue(sec)
        for field in fields:
            request.getElement("fields").appendValue(field)

        self.session.sendRequest(request)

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
                            raise BloombergQuotaError(
                                f"Bloomberg quota/capacity in {sec_name}.{field}="
                                f"'{val}' — STOP, do not retry"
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

        self.session.sendRequest(request)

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

        self.session.sendRequest(request)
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
        request = self._service.createRequest("ReferenceDataRequest")
        request.getElement("securities").appendValue(security)
        request.getElement("fields").appendValue(field)

        if overrides:
            ovrd_elem = request.getElement("overrides")
            for k, v in overrides.items():
                ovrd = ovrd_elem.appendElement()
                ovrd.setElement("fieldId", k)
                ovrd.setElement("value", str(v))

        self.session.sendRequest(request)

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
                                row[elem.name()] = elem.getValueAsString()
                            results.append(row)

        return results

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
