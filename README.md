# OpusBloomberg

Bloomberg BLPAPI connection library for macOS via Parallels.

## Files

| File | Purpose |
|---|---|
| `bloomberg_connect.py` | Auto-setup: starts bbcomm, port forwarding, firewall, tests connection |
| `bbg.py` | Reusable `BBG` class and `bloomberg_setup()` for any script |
| `__init__.py` | Package init for cross-repo imports |
| `CLAUDE.md` | AI assistant instructions for using this library from other repos |
| `.venv/` | Conda environment (Python 3.12, blpapi, pandas, numpy, etc.) |

## Usage From This Repo

```bash
# Step 1: Open Bloomberg Terminal on Windows (Parallels)
# Step 2: Run the connection script
conda run -p .venv python bloomberg_connect.py
# Step 3: Use BBG in your scripts
conda run -p .venv python bbg.py  # runs built-in tests
```

## Usage From Any Other Repo

```python
import sys
sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
from bbg import BBG, bloomberg_setup

bloomberg_setup()  # run once per session

with BBG() as bbg:
    data = bbg.ref("AAPL US Equity", ["PX_LAST", "NAME"])
    history = bbg.hist("SPX Index", "PX_LAST", "20250101", "20260201")
```

Run scripts with the conda env:
```bash
conda run -p "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/.venv" python your_script.py
```

## Connection Architecture

```
macOS Python ──TCP:8194──> Windows 11 VM (IP auto-detected)
                               │ port forward (netsh)
                           bbcomm.exe (127.0.0.1:8194)
                               │
                           Bloomberg Terminal → Bloomberg Servers
```

**VM IP is auto-detected.** Parallels networking can switch between shared mode
(`10.211.55.x`) and bridged mode (`10.0.1.x`). The `BBG()` class and
`bloomberg_connect.py` detect the correct IP automatically by querying
`ipconfig` on the VM and testing TCP connectivity.

## Installed Packages

`blpapi 3.25.12.1`, `pandas`, `numpy`, `openpyxl`, `matplotlib`, `scipy`

```bash
# Add more:
conda install -p .venv -c conda-forge <package>
```

---
Last Updated: 2026-02-06
