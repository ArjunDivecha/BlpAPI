# ASKB discovery → DAPI fetch

Built and live-verified 2026-06-17 (macOS host ↔ Windows 11 Parallels guest).

## The use case (read this first)

**ASKB tells you HOW to get the data; the DAPI bridge actually GETS it.**

Bloomberg ASKB (Beta) is the Terminal's AI assistant. It is GUI-only — there is no ASKB API.
We wrap it so it returns a **structured API recipe** (fields, BQL, BDP/BDH, overrides). You then
execute that recipe over the normal OpusBloomberg DAPI socket bridge (`bbg.py`, port 8194).

```
question ──▶ askb_discover()  ──▶ recipe (BQL / fields / overrides, confidence=medium)
                                      │
                                      ▼
                          validate + fetch over DAPI (bbg.py / //blp/bqlsvc)  ──▶ real data
```

Do NOT route bulk or real-time data through ASKB — it is serial, GUI-bound (~1–4 min/uncached
query), and beta-accuracy. Use it once to discover the recipe, then pull many times via DAPI.

## Why there are two bridges (don't confuse them)

| Need | Bridge | Why it works |
|---|---|---|
| Bloomberg **data** (BQL/BDP/BDH/BDS) | OpusBloomberg **socket** bridge → `localhost`/`10.211.55.3:8194` | BLPAPI is a session-agnostic TCP protocol |
| **ASKB** (GUI automation) | **HTTP MCP** server in the guest's *interactive* session → `http://10.211.55.3:8765/mcp` | ASKB drives a live desktop window; must run in session 1, exposed over HTTP |

`prlctl exec` runs as a **non-interactive system context (session 0)** — no desktop, no user
PATH, the Store `python` alias won't even execute. So ASKB's GUI work can't be launched directly
via `prlctl`; it must run in session 1 (see launch below).

## Using it (from macOS Claude Code)

Once registered (see setup), the MCP tools are available in Mac sessions:

- `askb_status()` → `{available, window}` — cheap, no LLM; confirms the ASKB window is open.
- `askb_discover(question, validate=False, use_cache=True, wait_seconds=35)` → recipe dict with
  keys: `security, api_route, field_mnemonic, bql_query, bdp_formula, bdh_formula, overrides,
  date_handling, entitlements_or_limitations, minimal_test, validation_status, confidence, notes`.
- `askb_clear_cache()` → empties the recipe cache.

Recipes are cached (keyed by question hash) in
`C:\Users\arjundivecha\.claude\skills\ASKB\bloomberg_knowledge\field_dictionary.json`
(mount: `/Volumes/[C] Windows 11.hidden/Users/arjundivecha/.claude/skills/ASKB/bloomberg_knowledge/field_dictionary.json`).
Cache hits return instantly. `discover_recipe` writes the cache **itself**, so a recipe persists
even if the MCP/HTTP client times out mid-call — re-read the cache rather than re-running.

### Then fetch it over DAPI (the actual data)

The recipe is advisory (`confidence: medium`, `validation_status: unvalidated`). Validating it
over DAPI is the whole point — and follows the skill's normal 1-security-first rule:

```python
import sys
sys.path.insert(0, '/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg')
from bbg import BBG, bloomberg_setup
bloomberg_setup()
with BBG() as bbg:
    # per-CUSIP fields from recipe.field_mnemonic — confirm 1 security before a batch
    bbg.ref("13063BPK0 Muni", ["MUNI_ISSUE_TYP", "STATE_CODE", "MATURITY"])
```

- **Screening / universe** (the bond LIST) lives in `recipe.bql_query` (e.g.
  `filter(municipalsuniv('active'), STATE_CODE=='CA' AND MUNI_ISSUE_TYP=='General Obligation'
  AND MATURITY > 2041-06-17)`). Run BQL over `//blp/bqlsvc` with the EXCEL unlock — see
  `bql.md` / `bql-extended.md` for grammar and `repo-index.md` for a working executor.
- **Per-security fields** come from `recipe.field_mnemonic` → `bbg.ref` / `bbg.hist` / `bbg.bds`.
- Honor `recipe.overrides` (e.g. `SETTLE_DT`, `YAS_BOND_YLD`) as BLPAPI override pairs.
- Watch `recipe.notes` — ASKB flags enumeration/grammar items to confirm via `FLDS<GO>` /
  `MSRC<GO>` before production (e.g. `MUNI_ISSUE_TYP` may split 'General Obligation' vs
  'General Obligation Limited').

## Setup / operations (how the bridge was built — reproduce or repair)

Server file: `C:\Users\arjundivecha\.claude\skills\ASKB\scripts\askb_mcp_server.py`
(supports `--http`; env `ASKB_HOST` default `0.0.0.0`, `ASKB_PORT` default `8765`).
Launcher: `scripts\run-http.cmd`. Real interpreter (the Store alias won't run non-interactively):
`C:\Users\arjundivecha\AppData\Local\Python\pythoncore-3.14-64\python.exe`.

1. **Launch in the interactive session** (escapes session 0) via a scheduled task with `/it`:
   ```
   prlctl exec "Windows 11" cmd.exe /c "schtasks /create /tn ASKB-HTTP /tr \"C:\Users\arjundivecha\.claude\skills\ASKB\scripts\run-http.cmd\" /sc onlogon /ru arjundivecha /it /f"
   prlctl exec "Windows 11" cmd.exe /c "schtasks /run /tn ASKB-HTTP"
   ```
   `/sc onlogon` = survives guest reboot; `/it` = runs in the logged-on desktop (session 1).
2. **Firewall** (once): `netsh advfirewall firewall add rule name=ASKB-MCP-8765 dir=in action=allow protocol=TCP localport=8765`.
3. **Server config** (already in `main()`): for the trusted Parallels link, disable MCP's
   DNS-rebinding guard or it returns `421 Invalid Host header` to a non-localhost Host:
   `TransportSecuritySettings(enable_dns_rebinding_protection=False)` + `stateless_http=True`.
4. **Register on the Mac:**
   `claude mcp add --transport http askb http://10.211.55.3:8765/mcp -s user`

## Preconditions & troubleshooting

- **Bloomberg Terminal must be open and logged in, with `ASKB <GO>` open** in the guest, or
  `askb_status` returns `available:false` and `askb_discover` errors.
- **Mac shows `✘ Failed to connect`** → server not running. Restart:
  `prlctl exec "Windows 11" cmd.exe /c "taskkill /f /im python.exe & schtasks /run /tn ASKB-HTTP"`
  then confirm `netstat -an | findstr :8765` shows `LISTENING`.
- **Recreating the task with `/f` kills the running instance** — always `schtasks /run` again after.
- **`421 Invalid Host header`** → rebinding protection re-enabled / server not patched (step 3).
- **Uncached discovery seems to hang (~1–4 min)** → normal; it's driving the GUI. The HTTP client
  may time out, but the recipe still lands in `field_dictionary.json` — read it from there.
- Server log (guest): `C:\Users\arjundivecha\AppData\Local\Temp\askb_http.log` (note: `prlctl`'s
  `%TEMP%` is SYSTEM's, not arjundivecha's — read the absolute path).
- Encoding: server forces UTF-8 on subprocess stdout (Windows default cp1252 mangled em-dashes
  into `â€"`). Verified clean on the muni recipe 2026-06-17.

## Self-healing + monitoring (added 2026-07-22)

**What broke:** the guest rebooted 2026-07-21 09:23. `ASKB-HTTP` had an
**onlogon-only** trigger, so the server never came back, and the outage was
discovered a day later only when a Mac session got `ConnectionRefused`.

**Fix 1 — the task now self-heals.** `ASKB-HTTP` carries a **CalendarTrigger**
(daily, `<Repetition>` every `PT10M`, indefinite) *in addition to* the logon
trigger. Every 10 minutes it attempts to start; if the server is already healthy
the attempt is a no-op, because the task is `MultipleInstancesPolicy=IgnoreNew`
**and** `run-http.cmd` runs python in the FOREGROUND (so a live server means a
live task instance). Verified by killing python and watching it return unaided in
~190s.

> **Trap:** putting the `<Repetition>` on the **LogonTrigger** does NOT arm it —
> `schtasks /query /v` shows `Next Run Time: N/A`. A logon trigger's repetition
> only starts when a logon event fires, so re-registering the task after logon
> leaves it inert. It must be a **CalendarTrigger** to fire on wall-clock time.
> Always confirm with:
> `schtasks /query /tn ASKB-HTTP /fo LIST /v | findstr /i "Next Run"` →
> must show a real time and `Repeat: Every: 0 Hour(s), 10 Minute(s)`.

Restorable copy of the working task definition:
`claude-skill/references/askb-ops/ASKB-HTTP.task.xml`
```
prlctl exec "Windows 11" cmd.exe /c "schtasks /create /tn ASKB-HTTP /xml <path-in-guest> /f"
prlctl exec "Windows 11" cmd.exe /c "schtasks /run /tn ASKB-HTTP"
```

**Fix 2 — NightWatch watches it.** The `askb_bridge` preflight
(`NightWatch/overseer/preflight.py`, every pass) TCP-probes 8765 and alerts ONLY
when the VM is running AND Bloomberg's 8194 answers but 8765 is dead — i.e. the
machine is in Bloomberg-working state but this bridge specifically died. A
powered-off VM or logged-out Terminal is `bloomberg_vm`'s alert, not a second
alarm for the same cause. The alert text names the fix command.

**Editing the task from macOS — quoting gotcha.** `prlctl exec ... powershell
-Command "...<Trigger>..."` fails with `ExpectedValueExpression`: the `<` and `>`
are eaten as shell redirection en route to the guest. Use
`powershell -NoProfile -EncodedCommand <base64-utf16le>` instead. Also note
`Get-ScheduledTask`/`Set-ScheduledTask` are NOT available in that context — edit
the exported XML and re-import with `schtasks /create /xml ... /f`.
