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

from bbg import BBG
from bloomberg_connect import connect

__all__ = ["BBG", "connect"]
