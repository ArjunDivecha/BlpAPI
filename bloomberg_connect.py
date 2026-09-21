"""
=============================================================================
SCRIPT NAME: bloomberg_connect.py
=============================================================================

INPUT FILES:
- None (connects to Bloomberg Terminal via Parallels Windows VM)

OUTPUT FILES:
- outputs/connection_log.txt: Log of connection setup steps and status

VERSION: 1.0
LAST UPDATED: 2026-02-06
AUTHOR: Arjun Divecha / OpusBloomberg

DESCRIPTION:
Automatically sets up the Bloomberg API (BLPAPI) connection from macOS to
the Bloomberg Terminal running on Windows 11 via Parallels. This script:

1. Checks that the Parallels Windows VM is running
2. Checks if Bloomberg Terminal processes are active
3. Starts bbcomm.exe (the BLPAPI server) if not already running
4. Ensures port forwarding from VM's external IP to localhost:8194
5. Ensures Windows Firewall allows port 8194
6. Tests TCP connectivity from macOS
7. Tests a live Bloomberg data pull (AAPL last price)

USAGE:
    conda run -p .venv python bloomberg_connect.py

    Or after activating the conda environment:
    python bloomberg_connect.py

DEPENDENCIES:
- blpapi (installed via conda-forge)
- subprocess (standard library)

NOTES:
- Bloomberg Terminal must be open and logged in on the Windows side FIRST
- VM IP is AUTO-DETECTED (works with both shared and bridged Parallels networking)
- bbcomm.exe location: C:\\blp\\DAPI\\bbcomm.exe
- Port forwarding and firewall rules persist across Windows reboots
- bbcomm.exe does NOT persist across reboots — this script restarts it
=============================================================================
"""

import subprocess
import socket
import sys
import os
import time
from datetime import datetime

from quota_guard import (
    BloombergHardStop,
    assert_bloomberg_calls_allowed,
    is_quota_error,
    record_quota_breach,
)

# =============================================================================
# CONFIGURATION
# =============================================================================

# Parallels VM name (as shown in prlctl list)
VM_NAME = "Windows 11"

# Bloomberg bbcomm.exe path on Windows
BBCOMM_PATH = r"C:\blp\DAPI\bbcomm.exe"

# Default connection settings (auto-detected — see check_vm_running)
DEFAULT_VM_IP = "10.211.55.3"  # fallback only; real IP is auto-detected
BLOOMBERG_PORT = 8194

# Output log directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(SCRIPT_DIR, "outputs")
LOG_FILE = os.path.join(LOG_DIR, "connection_log.txt")


# =============================================================================
# LOGGING HELPERS
# =============================================================================

def setup_logging():
    """Create output directory and log file."""
    os.makedirs(LOG_DIR, exist_ok=True)
    return open(LOG_FILE, "a")

def log(msg, log_file=None):
    """Print message to console and optionally write to log file."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    full_msg = f"[{timestamp}] {msg}"
    print(full_msg)
    if log_file:
        log_file.write(full_msg + "\n")
        log_file.flush()


# =============================================================================
# STEP 1: CHECK PARALLELS VM IS RUNNING
# =============================================================================

def check_vm_running(log_file=None):
    """
    Check that the Parallels Windows VM is running.
    
    Returns:
        str or None: The VM's IP address if running, None if not.
    """
    log("=" * 60, log_file)
    log("STEP 1: Checking Parallels Windows VM...", log_file)
    log("=" * 60, log_file)

    try:
        result = subprocess.run(
            ["prlctl", "list", "-a"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            log(f"  ERROR: prlctl failed: {result.stderr.strip()}", log_file)
            return None

        # Check if our VM is running
        for line in result.stdout.splitlines():
            if VM_NAME in line and "running" in line.lower():
                log(f"  OK: '{VM_NAME}' is running", log_file)
                break
        else:
            log(f"  ERROR: '{VM_NAME}' is NOT running", log_file)
            log("  Please start Windows 11 in Parallels first.", log_file)
            return None

    except FileNotFoundError:
        log("  ERROR: prlctl not found. Is Parallels installed?", log_file)
        return None
    except subprocess.TimeoutExpired:
        log("  ERROR: prlctl timed out", log_file)
        return None

    # Get Windows VM IP address via ipconfig
    # NOTE: The VM can be on different subnets depending on Parallels
    # networking mode (shared = 10.211.55.x, bridged = 10.0.1.x, etc.)
    # We find ALL IPv4 addresses and test which one has port 8194 reachable.
    log("  Detecting VM IP address...", log_file)
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", "ipconfig"],
            capture_output=True, text=True, timeout=15
        )
        # Parse IPv4 addresses, dropping link-local/APIPA (169.254.x) and obvious
        # non-Parallels virtual adapters (Hyper-V/WSL vEthernet 172.x).
        candidate_ips = []
        for line in result.stdout.splitlines():
            if "IPv4 Address" in line:
                ip = line.split(":")[-1].strip()
                if ip and not ip.startswith("169.254.") and not ip.startswith("172."):
                    candidate_ips.append(ip)

        if not candidate_ips:
            # FAIL LOUDLY — do NOT silently fall back to a hardcoded IP. A silent
            # default masks the real failure (guest not logged in / wrong subnet)
            # and makes it surface 3 steps later as a confusing TCP timeout.
            log("  ERROR: Could not detect any usable VM IPv4 address.", log_file)
            log("  Is the Windows guest logged in interactively? `prlctl exec` needs an "
                "active user session — a locked / session-0 guest returns nothing.", log_file)
            return None

        # Prefer the Parallels shared/bridged ranges; else take the first survivor.
        # (Port-8194 reachability for the chosen IP is verified in Step 6.)
        vm_ip = next((ip for ip in candidate_ips
                      if ip.startswith("10.211.55.") or ip.startswith("10.0.1.")),
                     candidate_ips[0])
        log(f"  Found IP(s): {', '.join(candidate_ips)} -> using {vm_ip}", log_file)
        return vm_ip

    except subprocess.TimeoutExpired:
        log("  ERROR: `prlctl exec ipconfig` timed out — is the VM responsive?", log_file)
        return None
    except Exception as e:
        # No silent hardcoded fallback (FAIL IS FAIL).
        log(f"  ERROR: VM IP detection failed: {e}", log_file)
        return None


# =============================================================================
# STEP 2: CHECK BLOOMBERG TERMINAL IS RUNNING
# =============================================================================

def check_bloomberg_running(log_file=None):
    """
    Check that Bloomberg Terminal processes are running on Windows.
    
    Returns:
        bool: True if Bloomberg is running, False otherwise.
    """
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 2: Checking Bloomberg Terminal...", log_file)
    log("=" * 60, log_file)

    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", "tasklist"],
            capture_output=True, text=True, timeout=15
        )

        # Look for key Bloomberg processes
        bloomberg_processes = []
        key_names = ["bplus64", "bplus.wtk2", "blptcserver", "bbsvchost",
                     "blpsmarthost", "blpwtk2", "blpcbbap"]

        for line in result.stdout.splitlines():
            line_lower = line.lower()
            for name in key_names:
                if name in line_lower:
                    process_name = line.split()[0] if line.split() else line
                    if process_name not in bloomberg_processes:
                        bloomberg_processes.append(process_name)

        if bloomberg_processes:
            log(f"  OK: Bloomberg is running ({len(bloomberg_processes)} processes found)", log_file)
            for p in bloomberg_processes[:5]:
                log(f"      - {p}", log_file)
            if len(bloomberg_processes) > 5:
                log(f"      ... and {len(bloomberg_processes) - 5} more", log_file)
            return True
        else:
            # prlctl's tasklist can miss Terminal processes in another Windows
            # session even while the Terminal is logged in and serving data
            # (observed 2026-06-10: only bbcomm.exe visible, yet live pulls
            # worked). This check is a pre-flight heuristic only - continue and
            # let Step 7 (actual Bloomberg data pull) be the authoritative gate.
            log("  WARNING: No Bloomberg Terminal processes visible via prlctl tasklist.", log_file)
            log("  Continuing anyway - the data-pull test (Step 7) will decide.", log_file)
            return True

    except Exception as e:
        log(f"  ERROR: Could not check Bloomberg processes: {e}", log_file)
        return False


# =============================================================================
# STEP 3: START BBCOMM.EXE (THE BLPAPI SERVER)
# =============================================================================

def ensure_bbcomm_running(log_file=None):
    """
    Check if bbcomm.exe is running, and start it if not.
    
    Returns:
        bool: True if bbcomm is running (or was started), False on failure.
    """
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 3: Ensuring bbcomm.exe is running...", log_file)
    log("=" * 60, log_file)

    # Check if bbcomm is already running
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", "tasklist"],
            capture_output=True, text=True, timeout=15
        )
        if "bbcomm.exe" in result.stdout.lower():
            log("  OK: bbcomm.exe is already running", log_file)
            return True
    except Exception as e:
        log(f"  WARN: Could not check bbcomm status: {e}", log_file)

    # Start bbcomm.exe
    log(f"  Starting bbcomm.exe from {BBCOMM_PATH}...", log_file)
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", f"start {BBCOMM_PATH}"],
            capture_output=True, text=True, timeout=15
        )

        # Wait for it to start
        log("  Waiting 3 seconds for bbcomm to initialize...", log_file)
        time.sleep(3)

        # Verify it started
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", "tasklist"],
            capture_output=True, text=True, timeout=15
        )
        if "bbcomm.exe" in result.stdout.lower():
            log("  OK: bbcomm.exe started successfully", log_file)
            return True
        else:
            log("  ERROR: bbcomm.exe failed to start", log_file)
            log(f"  Check that {BBCOMM_PATH} exists on Windows", log_file)
            return False

    except Exception as e:
        log(f"  ERROR: Failed to start bbcomm.exe: {e}", log_file)
        return False


# =============================================================================
# STEP 4: ENSURE PORT FORWARDING (Windows netsh)
# =============================================================================

def ensure_port_forwarding(vm_ip, log_file=None):
    """
    Ensure Windows port forwarding is set up so macOS can reach bbcomm.
    bbcomm only listens on 127.0.0.1:8194, so we forward from the
    VM's external IP to localhost.
    
    Args:
        vm_ip: The Windows VM's IP address (auto-detected)
    
    Returns:
        bool: True if port forwarding is in place.
    """
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 4: Ensuring port forwarding...", log_file)
    log("=" * 60, log_file)

    # Check if port forwarding already exists
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c",
             "netsh interface portproxy show v4tov4"],
            capture_output=True, text=True, timeout=10
        )

        if "8194" in result.stdout and vm_ip in result.stdout:
            log("  OK: Port forwarding already configured", log_file)
            log(f"      {vm_ip}:8194 -> 127.0.0.1:8194", log_file)
            return True

    except Exception as e:
        log(f"  WARN: Could not check port forwarding: {e}", log_file)

    # Create port forwarding rule
    log(f"  Creating port forward: {vm_ip}:8194 -> 127.0.0.1:8194", log_file)
    try:
        cmd = (
            f"netsh interface portproxy add v4tov4 "
            f"listenport=8194 listenaddress={vm_ip} "
            f"connectport=8194 connectaddress=127.0.0.1"
        )
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", cmd],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            log("  OK: Port forwarding rule created", log_file)
            return True
        else:
            log(f"  ERROR: Failed to create port forward: {result.stderr}", log_file)
            return False

    except Exception as e:
        log(f"  ERROR: Port forwarding setup failed: {e}", log_file)
        return False


# =============================================================================
# STEP 5: ENSURE FIREWALL RULE
# =============================================================================

def ensure_firewall_rule(log_file=None):
    """
    Ensure Windows Firewall allows incoming connections on port 8194.
    
    Returns:
        bool: True if firewall rule is in place.
    """
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 5: Ensuring Windows Firewall rule...", log_file)
    log("=" * 60, log_file)

    # Check if rule already exists
    try:
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c",
             'netsh advfirewall firewall show rule name="Bloomberg API"'],
            capture_output=True, text=True, timeout=10
        )
        if "Bloomberg API" in result.stdout:
            log("  OK: Firewall rule 'Bloomberg API' already exists", log_file)
            return True

    except Exception as e:
        log(f"  WARN: Could not check firewall rules: {e}", log_file)

    # Create firewall rule
    log("  Creating firewall rule for port 8194...", log_file)
    try:
        cmd = (
            'netsh advfirewall firewall add rule name="Bloomberg API" '
            'dir=in action=allow protocol=TCP localport=8194'
        )
        result = subprocess.run(
            ["prlctl", "exec", VM_NAME, "cmd.exe", "/c", cmd],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            log("  OK: Firewall rule created", log_file)
            return True
        else:
            log(f"  ERROR: Failed to create firewall rule: {result.stderr}", log_file)
            return False

    except Exception as e:
        log(f"  ERROR: Firewall rule setup failed: {e}", log_file)
        return False


# =============================================================================
# STEP 6: TEST TCP CONNECTIVITY FROM macOS
# =============================================================================

def test_tcp_connectivity(vm_ip, log_file=None):
    """
    Test raw TCP connectivity from macOS to port 8194 on the Windows VM.
    
    Args:
        vm_ip: The Windows VM's IP address
    
    Returns:
        bool: True if port 8194 is reachable.
    """
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 6: Testing TCP connectivity from macOS...", log_file)
    log("=" * 60, log_file)

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    try:
        s.connect((vm_ip, BLOOMBERG_PORT))
        s.close()
        log(f"  OK: Port {BLOOMBERG_PORT} is reachable on {vm_ip}", log_file)
        return True
    except socket.timeout:
        log(f"  ERROR: Connection to {vm_ip}:{BLOOMBERG_PORT} timed out", log_file)
        log("  Possible causes:", log_file)
        log("  - Windows firewall blocking the port", log_file)
        log("  - Port forwarding not active", log_file)
        log("  - bbcomm.exe not running", log_file)
        return False
    except ConnectionRefusedError:
        log(f"  ERROR: Connection to {vm_ip}:{BLOOMBERG_PORT} refused", log_file)
        log("  bbcomm.exe may not be running", log_file)
        return False
    except Exception as e:
        log(f"  ERROR: TCP test failed: {e}", log_file)
        return False


# =============================================================================
# STEP 7: TEST BLOOMBERG DATA PULL
# =============================================================================

def test_bloomberg_data(vm_ip, log_file=None):
    """
    Test a live Bloomberg data pull (AAPL last price) via BLPAPI.
    
    Args:
        vm_ip: The Windows VM's IP address
    
    Returns:
        bool: True if data was successfully retrieved.
    """
    assert_bloomberg_calls_allowed("refdata")
    log("", log_file)
    log("=" * 60, log_file)
    log("STEP 7: Testing Bloomberg data pull...", log_file)
    log("=" * 60, log_file)

    try:
        import blpapi
    except ImportError:
        log("  ERROR: blpapi not installed", log_file)
        log("  Run: conda install -c conda-forge blpapi", log_file)
        return False

    log(f"  blpapi version: {blpapi.__version__}", log_file)

    # Create session
    opts = blpapi.SessionOptions()
    opts.setServerHost(vm_ip)
    opts.setServerPort(BLOOMBERG_PORT)
    session = blpapi.Session(opts)
    session._opus_bbg_managed = True  # this function scans its own responses for quota errors

    log(f"  Connecting to {vm_ip}:{BLOOMBERG_PORT}...", log_file)
    if not session.start():
        log("  ERROR: Could not start BLPAPI session", log_file)
        return False

    log("  Session started OK", log_file)

    if not session.openService("//blp/refdata"):
        log("  ERROR: Could not open //blp/refdata service", log_file)
        session.stop()
        return False

    log("  Reference data service opened OK", log_file)

    # Request AAPL last price as a simple test
    svc = session.getService("//blp/refdata")
    req = svc.createRequest("ReferenceDataRequest")
    req.getElement("securities").appendValue("AAPL US Equity")
    req.getElement("fields").appendValue("PX_LAST")
    req.getElement("fields").appendValue("NAME")
    assert_bloomberg_calls_allowed("refdata")
    session.sendRequest(req)

    success = False
    deadline = time.monotonic() + 45  # bounded: never spin forever on a half-open session
    try:
        while True:
            if time.monotonic() > deadline:
                log("  ERROR: data pull exceeded 45s with no RESPONSE "
                    "(Terminal logged out / session half-open?)", log_file)
                return False
            ev = session.nextEvent(2000)
            if ev.eventType() == blpapi.Event.TIMEOUT:
                continue
            if ev.eventType() in (blpapi.Event.RESPONSE, blpapi.Event.PARTIAL_RESPONSE):
                for msg in ev:
                    raw_message = msg.toPy()
                    if is_quota_error(raw_message):
                        incident = record_quota_breach(
                            source="OpusBloomberg/bloomberg_connect.py",
                            operation="connection health-check response",
                            payload=raw_message,
                            context={"security": "AAPL US Equity", "fields": ["PX_LAST", "NAME"]},
                            service="refdata",
                        )
                        raise BloombergHardStop(
                            f"Bloomberg health check returned a quota marker; incident={incident}"
                        )
                    if msg.hasElement("securityData"):
                        sd = msg.getElement("securityData")
                        for i in range(sd.numValues()):
                            sec = sd.getValue(i)
                            if sec.hasElement("securityError"):
                                err = sec.getElement("securityError")
                                log(f"  ERROR: {err.getElementAsString('message')}", log_file)
                            elif sec.hasElement("fieldData"):
                                fd = sec.getElement("fieldData")
                                name = fd.getElementAsString("NAME") if fd.hasElement("NAME") else "N/A"
                                px = fd.getElementAsString("PX_LAST") if fd.hasElement("PX_LAST") else "N/A"
                                log(f"  OK: {name} — Last Price: ${px}", log_file)
                                success = True
            if ev.eventType() == blpapi.Event.RESPONSE:
                break
    finally:
        session.stop()  # always release the session/socket, even on exception
    return success


# =============================================================================
# MAIN: RUN ALL STEPS
# =============================================================================

def connect(verbose=True):
    """
    Run all connection steps and return the VM IP if successful.
    
    Args:
        verbose: If True, print detailed output.
    
    Returns:
        str or None: VM IP address if connection succeeded, None otherwise.
    """
    assert_bloomberg_calls_allowed("refdata")
    log_file = setup_logging() if verbose else None

    if verbose:
        log("", log_file)
        log("=" * 60, log_file)
        log("  BLOOMBERG API CONNECTION SETUP", log_file)
        log(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", log_file)
        log("=" * 60, log_file)

    # Step 1: Check VM is running and get IP
    vm_ip = check_vm_running(log_file)
    if not vm_ip:
        if log_file:
            log_file.close()
        return None

    # Step 2: Check Bloomberg Terminal is running
    if not check_bloomberg_running(log_file):
        if log_file:
            log_file.close()
        return None

    # Step 3: Start bbcomm.exe if needed
    if not ensure_bbcomm_running(log_file):
        if log_file:
            log_file.close()
        return None

    # Step 4: Ensure port forwarding
    if not ensure_port_forwarding(vm_ip, log_file):
        if log_file:
            log_file.close()
        return None

    # Step 5: Ensure firewall rule
    if not ensure_firewall_rule(log_file):
        if log_file:
            log_file.close()
        return None

    # Step 6: Test TCP connectivity
    if not test_tcp_connectivity(vm_ip, log_file):
        if log_file:
            log_file.close()
        return None

    # Step 7: Test Bloomberg data pull
    if not test_bloomberg_data(vm_ip, log_file):
        if log_file:
            log_file.close()
        return None

    # All steps passed
    if verbose:
        log("", log_file)
        log("=" * 60, log_file)
        log("  ALL CHECKS PASSED — Bloomberg API is ready!", log_file)
        log(f"  Host: {vm_ip}  Port: {BLOOMBERG_PORT}", log_file)
        log("=" * 60, log_file)
        log("", log_file)

    if log_file:
        log_file.close()

    return vm_ip


# =============================================================================
# COMMAND LINE ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    result = connect(verbose=True)
    if result:
        print(f"\nReady to use Bloomberg API at {result}:{BLOOMBERG_PORT}")
        sys.exit(0)
    else:
        print("\nBloomberg connection setup FAILED. See errors above.")
        sys.exit(1)
