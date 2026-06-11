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
from typing import Dict, List, Optional, Union, Any
from datetime import datetime


# =============================================================================
# CONFIGURATION
# =============================================================================

DEFAULT_PORT = 8194
VM_NAME = "Windows 11"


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
        while True:
            event = self.session.nextEvent(10000)
            if event.eventType() in (blpapi.Event.RESPONSE,
                                     blpapi.Event.PARTIAL_RESPONSE):
                for msg in event:
                    if msg.hasElement("securityData"):
                        sd = msg.getElement("securityData")
                        for i in range(sd.numValues()):
                            sec = sd.getValue(i)
                            sec_name = sec.getElementAsString("security")

                            if sec.hasElement("securityError"):
                                err = sec.getElement("securityError")
                                results[sec_name] = {
                                    "error": err.getElementAsString("message")
                                }
                                continue

                            if sec.hasElement("fieldData"):
                                fd = sec.getElement("fieldData")
                                data = {}
                                for field in fields:
                                    if fd.hasElement(field):
                                        data[field] = fd.getElementAsString(field)
                                    else:
                                        data[field] = None
                                results[sec_name] = data

            if event.eventType() == blpapi.Event.RESPONSE:
                break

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
        while True:
            event = self.session.nextEvent(10000)
            if event.eventType() in (blpapi.Event.RESPONSE,
                                     blpapi.Event.PARTIAL_RESPONSE):
                for msg in event:
                    if msg.hasElement("securityData"):
                        sec_data = msg.getElement("securityData")

                        if sec_data.hasElement("securityError"):
                            err = sec_data.getElement("securityError")
                            raise ValueError(
                                f"Security error for {security}: "
                                f"{err.getElementAsString('message')}"
                            )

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

            if event.eventType() == blpapi.Event.RESPONSE:
                break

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
        while True:
            event = self.session.nextEvent(10000)
            if event.eventType() in (blpapi.Event.RESPONSE,
                                     blpapi.Event.PARTIAL_RESPONSE):
                for msg in event:
                    if not msg.hasElement("securityData"):
                        continue
                    sd = msg.getElement("securityData")
                    sec = sd.getElementAsString("security")
                    if sd.hasElement("securityError"):
                        continue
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
            if event.eventType() == blpapi.Event.RESPONSE:
                break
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
        while True:
            event = self.session.nextEvent(15000)
            if event.eventType() in (blpapi.Event.RESPONSE,
                                     blpapi.Event.PARTIAL_RESPONSE):
                for msg in event:
                    if msg.hasElement("securityData"):
                        sd = msg.getElement("securityData")
                        for i in range(sd.numValues()):
                            sec = sd.getValue(i)

                            if sec.hasElement("securityError"):
                                err = sec.getElement("securityError")
                                raise ValueError(
                                    f"Security error for {security}: "
                                    f"{err.getElementAsString('message')}"
                                )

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

            if event.eventType() == blpapi.Event.RESPONSE:
                break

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
        raise RuntimeError(
            "Bloomberg connection setup failed. "
            "Is Bloomberg Terminal running on Windows in Parallels?"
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
