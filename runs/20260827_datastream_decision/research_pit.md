# Russell PIT + Worldscope PIT research (deep-researcher agent, 2026-08-27)

## Russell/S&P PIT membership
- Mechanism: constituent lists L+code, historical via MMYY suffix (LS&PCOMP1218), monthly only. VERIFIED.
- S&P 500: dated lists back to Sept 1989 (LS&PCOMP0989). PASSES.
- Russell 3000: LFRUSS3L+MMYY from MAY 2005 ONLY — FAILS the 1996 requirement. (LSEG dev thread, medium conf.) Russell 1000 mnemonic/depth UNRESOLVED.
- FTSE Russell licensing inside Datastream: unresolved.
- DSWS may NOT support dated constituent lists as an as-of parameter (pydatastream README: "DSWS does not support fetching historical lists of constituents"); dated mnemonics work in Navigator/Excel — whether raw DSWS accepts LS&PCOMP0989 is INFERRED-untested.
- Dead-stock machinery is market-wide (DEADUS1-6, WSCOPEUS), not index-specific → PIT US universe = Ince-Porter reconstruction, not Russell lists.
- ALTERNATIVE: WRDS → FTSE/Russell Monthly Index Holdings (licensed; possibly 1978+) — the real route for PIT Russell to 1996.

## Worldscope PIT
- Worldscope in Datastream is NOT point-in-time: latest values per fiscal period; restated series only for periods from 2004, one prior year, separate series.
- WC05905 (EPS report date, 1992+ annual, 1998+ US interim) enables availability gating; US annual per-share data is CALENDAR-basis unless designated fiscal (gotcha); WC05350 fiscal period end.
- True PIT = Worldscope Point in Time product: as-of dates from 1992, press-release originals 1999+, orig+restated 2004+; delivery = FTP/QA Direct — Datastream NOT listed (factsheet). LSEG marketing conflict ("accessible via Workspace, Datastream, DataScope") unresolved — get in writing.
- Practical recipe: WC05350 alignment + WC05905 gating + 6mo/3mo lag convention.
