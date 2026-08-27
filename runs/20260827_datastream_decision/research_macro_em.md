# Macro/EM coverage research (deep-researcher agent, 2026-08-27)

1a. Reuters Polls CY GDP/CPI consensus — in Datastream content family (VERIFIED); 900+ indicators, history from 1999, twice-daily batch via DDL. CY-specific mnemonics, daily cadence, 34-country coverage UNRESOLVED (poll cycles are monthly/quarterly → daily CY history INFERRED-unlikely). Consensus Economics on Datastream keeps ONLY PREVIOUS 4 YEARS (Princeton, verified) — no 20-yr vintage CY consensus in Datastream.
1b. Release calendar (actual + survey median + timestamp) — WORKSPACE/RDP, NOT Datastream (high conf): `=ECI` RIC family (ECI_ACT_DT, ECON_ACT, RTR_POLL, ECON_PRIOR) via LSEG Data Library, REQUIRES WORKSPACE DESKTOP RUNNING. DSWS alone cannot replace Bloomberg ECO pipelines.
2. S&P Global PMI — LSEG-catalogued dataset (history from 1992); Datastream carriage INFERRED, licensing/pricing UNRESOLVED (likely premium add-on).
3. Exchange foreign flows KR/TW/TH/PH/ID — NO evidence of Datastream carriage; academic canon used exchanges + CEIC + Bloomberg. Budget for CEIC or direct exchange feeds.
4. Citi Economic Surprise — not in LSEG on available evidence (CESI built on Bloomberg surveys); substitute = roll-your-own from =ECI actual-vs-poll (Workspace dependency).
5. Sovereign rating HISTORIES — NOT in Datastream (current ratings only, EDSC verified); LSEG path = Workspace/Eikon Data API TR.IssuerRating(+Src, Sdate/EDate) or DataScope Select; agency pass-through fees assumed; LC/FC split unresolved.
Extras: VIX in Datastream (CBOEVIX, 1990+, medium conf); VIX3M unknown; MOVE unknown (ICE-licensed, don't assume); US aggregate short interest — no Datastream evidence (FINRA files free, bi-monthly, security-level).

Overall: several LSEG answers live in WORKSPACE, not DSWS — a Workspace seat becomes structurally required, changing the cost calculus.
