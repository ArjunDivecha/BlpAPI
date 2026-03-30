# OpusBloomberg — Internal Reference

This is the Bloomberg BLPAPI connection library. Cross-repo usage instructions are in the parent CLAUDE.md at `/Users/arjundivecha/Dropbox/AAA Backup/CLAUDE.md`.

## Files in this repo

| File | Purpose |
|---|---|
| `bloomberg_connect.py` | Auto-setup: starts bbcomm, port forwarding, firewall, tests connection |
| `bbg.py` | `BBG` class (ref, ref_batch, hist, ping) + `bloomberg_setup()` |
| `__init__.py` | Package init for cross-repo imports |
| `.venv/` | Conda env (Python 3.12, blpapi 3.25.12.1, pandas, numpy, etc.) |

## Modifying this library

- `DEFAULT_PORT` is in `bbg.py` (8194). VM IP is auto-detected by `detect_vm_ip()`
- `VM_NAME` and `BBCOMM_PATH` are in `bloomberg_connect.py`
- The conda env at `.venv` is shared by all repos that use Bloomberg
