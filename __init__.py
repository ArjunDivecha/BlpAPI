"""
OpusBloomberg — Bloomberg API connection library for macOS via Parallels.

Usage from any repo:
    import sys
    sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
    from bloomberg_connect import connect
    from bbg import BBG

    connect()  # Sets up bbcomm, port forwarding, firewall

    with BBG() as bbg:
        data = bbg.ref("AAPL US Equity", "PX_LAST")
"""

from bbg import BBG, BloombergQuotaError
from bloomberg_connect import connect
from quota_guard import (
    BloombergHardStop,
    assert_bloomberg_calls_allowed,
    is_quota_error,
    record_quota_breach,
    status as quota_status,
)

__all__ = [
    "BBG",
    "BloombergHardStop",
    "BloombergQuotaError",
    "assert_bloomberg_calls_allowed",
    "connect",
    "is_quota_error",
    "quota_status",
    "record_quota_breach",
]
