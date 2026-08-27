# Bloomberg Desktop vs LSEG Datastream — Decision Report

**Date:** 2026-08-27
**Author:** Claude (Fable 5), for Arjun Divecha
**Method:** code-level inventory of every Bloomberg-consuming repo (5 subagent audits), a 69-agent
adversarially-verified deep-research run on LSEG/Datastream, and 6 targeted follow-up research
agents on the gaps. All coverage claims below are labeled by verification status.

**Inputs (this directory):** MASTER_INVENTORY.md, deep_research_round1_report.md,
research_derivatives_tail.md, research_pit.md, research_pricing_limits.md,
research_macro_em.md, research_funds_etf_estimates.md, research_port_replacement.md,
inventory_*.md (5 files).

---

## Bottom line

**Do not switch outright. Datastream cleanly replaces roughly the "boring" 60% of your usage
(macro, yields, swaps, FX spot/forwards, futures, fundamentals, equity prices) but fails or
degrades a long tail that your *daily production loops* depend on — and the cost advantage is
unproven because LSEG doesn't publish prices and Datastream became a Workspace add-on in
October 2025.** Several of the LSEG answers to your hardest categories (eco-release surveys,
ratings history, ETF NAV, GICS) live in **Workspace APIs, not Datastream/DSWS** — so the
realistic LSEG configuration is a Workspace seat + Datastream add-on + 3-5 content
entitlements, which is no longer obviously cheaper than the $31,980 Terminal. And cancelling
the Terminal kills PORT regardless of data replication.

The rational sequence: **get LSEG's itemized quote and a trial, run the 15-series pilot
checklist below, and only then decide.** My prior from the evidence: the switch clears
economically only if LSEG lands *well* under ~$20k all-in AND the pilot passes at least the
CDS/OAS/flows categories — and even then you carry a 2-3 month migration of ~15 collectors
and ~2,000 verified tickers, plus a self-built PORT replacement.

---

## 1. What you actually use (measured, not assumed)

Code audits of every repo found **10 active consumers** (ASADO + geopolitical fork daily loops,
Early Warning weekly, Economic Surprise Lab, Global Data Mart, 200-week-quality annual,
13F, plus one-off backfills) and the master ledger (2026-08-13→27) shows real consumption of
roughly **2-4k hits/day** — far inside Bloomberg's 500k/day. The binding Bloomberg constraints
have been the **undisclosed monthly unique-security cap**, **BQL compute capacity**, the
**no-server/no-cloud desktop licence**, and the **Parallels VM plumbing**, not volume.

Two feared dependencies dissolved under audit: ASADO's "WIRP" collector actually pulls plain
policy-rate levels (portable anywhere), and 13F's fund holdings come from SEC EDGAR, not
Bloomberg. Two new ones surfaced: **PRTU→PORT daily upload** (ArjunBloomberg.py) and the
intraday `bdib()` (recently added, **no production consumer** — not load-bearing).

## 2. Category-by-category verdict

Confidence: ✅ verified from primary sources · 🟡 likely but unverified in the specific form needed · ❌ verified negative or no evidence found · ⬜ unknown, needs trial/quote.

### Replicates cleanly in Datastream/DSWS

| Category (consumer) | Verdict |
|---|---|
| National macro: CPI, IP, M2, debt/GDP, 34 countries (ASADO) | ✅ Datastream's core strength; history often deeper than BBG |
| Policy rates daily (ASADO) | ✅ central-bank series are standard Datastream content |
| Sovereign benchmark yields 2-30Y (ASADO) | 🟡 strong bond-market coverage; the specific EM constant-maturity constructions need per-country pilot checks |
| OIS/IRS 10Y swaps, 18 ccys (ASADO) | 🟡 standard content, construction check needed |
| FX spot + 3M forwards + NDFs (ASADO) | ✅ WM/Refinitiv, 80+ sources, history to 1950; per-pair NDF check in pilot |
| Futures continuous series (GDM) | ✅ mechanics verified: 6 selectable roll rules via mnemonic (00-05), individual months addressable; ⬜ 12-deep term structure + full 60-contract breadth |
| Sovereign 5Y/1Y CDS, 20 countries (ASADO) | ✅ in Datastream (127 sovereign series, 68 countries, tenors 0-30Y) — **but** a 2005+ continuous series must splice CMA (→2010-09) onto Refinitiv composite; D14-definition handling unresolved |
| US equity daily OHLCV + total return, delisted incl. (GDM, WSH, VPG) | ✅ with mandatory Ince-Porter cleaning screens; post-screening comparable to CRSP (verified literature); dead stocks via DEADUS1-6 lists |
| Worldscope fundamentals: ratios + raw items, annual fiscal (200wk, GDM, BEB) | ✅ WC datatypes via DSWS; gotchas: US annual per-share data is calendar-basis, ratio formulas differ from Bloomberg's |
| S&P 500 PIT membership (Early Warning breadth) | ✅ dated lists LS&PCOMP+MMYY back to Sept 1989 |
| Per-security US short interest (Early Warning, ASADO ETFs) | ✅ surprise finding: Datastream datatype `SID`, semi-monthly, all US venues (ETF population unverified) |
| VIX (Early Warning) | ✅ CBOEVIX, 1990+ (VIX3M ⬜) |
| CUSIP/ISIN/SEDOL resolution (13F) | ✅ DSWS accepts CUSIP natively; dead-CINS behavior ⬜ |
| Dividend/split event histories (GDM) | 🟡 standard Datastream/Worldscope content; buyback-history equivalent needs check |

### Degraded or different construction

| Category | What happens |
|---|---|
| Consensus GDP/CPI forecasts by calendar year, daily (ASADO ECFC daily loop) | ❌ as-built. Reuters Polls is in Datastream but CY-specific daily-history series unverified and cadence is poll-cycle; Consensus Economics in Datastream keeps only **4 years** of history. The daily-updating 2008+ panel you built cannot be reproduced; a monthly approximation might |
| I/B/E/S estimates FY1/FY2 (GDM daily BEST_* pulls) | ❌ daily as-built: stored history is **monthly snapshots** (verified from the I/B/E/S-on-Datastream guide); daily values exist live but are never stored. Fine for monthly research, kills daily revision signals. Full history is a separate entitlement (Premium tier = 18 months only) |
| Eco releases: actual + survey median + release date (Economic Surprise Lab, ASADO) | ❌ in Datastream. The equivalent (`=ECI` RICs, ECON_ACT/RTR_POLL/ECI_ACT_DT) lives in **Workspace/LSEG Data Library and requires the Workspace desktop running** — same desktop-tether pattern you're trying to escape |
| Sovereign ratings 20Y history (ASADO fork BQL loop) | ❌ Datastream carries **current** ratings only; history needs Workspace `TR.IssuerRating` or DataScope + agency pass-through licences |
| Russell 1000/3000 PIT membership to 1996 (GDM, VPG, BEB, 200wk backtests) | ❌ Russell 3000 dated lists start **May 2005**; Russell 1000 unknown; raw DSWS may not fetch dated lists at all. Fix: **WRDS FTSE/Russell monthly holdings** (separate subscription) or keep your already-pulled Bloomberg history (2000-2025 panels are on disk) |
| Worldscope point-in-time vintages (GDM, LifeCycle) | ❌ Worldscope-in-Datastream is restated-latest, not PIT (restatement series only 2004+, 1 year back). True PIT = separate Worldscope PIT product on FTP/QA rails; LSEG marketing claims conflict — get in writing. Workaround: WC05905 report-date gating + lag conventions |
| ETF NAV/AUM/flows (ASADO daily ETF layer) | ❌ as-built: NAV/TNA are Workspace `TR.Fund*` fields, not proven Datastream datatypes; **shares-outstanding history unresolved** so the shares×NAV flow method is at risk. Lipper Fund Flows (separate product, US 1992+) gives ready-made flows |
| GICS classifications (13F, WSH, 200wk) | ❌ as datatype: GICS is Workspace-side and separately entitled; Datastream natives are ICB/TRBC — sector-keyed pipelines need remapping and results will shift at boundaries |
| Hedge-fund universe + returns (13F fundsuniv) | ⬜ Lipper TASS appears alive (WRDS lists it active) but scale parity with 11,760 US funds unconfirmed; treat as at-risk |

### Lost outright (no LSEG path found)

| Category | Consequence |
|---|---|
| **PORT** + PRTU workflow | Gone with the Terminal. No commercial retail-price equivalent exists. Replacement = local Python (Brinson ~50 lines pandas + FF factor regressions + iShares constituent CSVs for benchmark weights) + IBKR PortfolioAnalyst free tier. Honest gap: no Barra-style ex-ante risk model |
| Bloomberg Barclays OAS (LF98OAS 1994+, LUACOAS 1990+) (Early Warning weekly) | Bloomberg-owned indices, definitionally gone. ICE BofA in Datastream: **no evidence either way**; FRED's free ICE BofA series shrink to 3-year windows **April 2026**. This series family is genuinely endangered outside Bloomberg |
| CDX/iTraxx on-the-run (knowledge-base capability) | Not in Datastream post-2010; separate broker-CDS catalogue product |
| FX vol surfaces: ATM/RR/BF 24 pairs (ASADO stress signals) | Separate LSEG product ("FX Option Volatility Surfaces", 2006+, ~30k RICs) delivered via DDL — not evidently DSWS-addressable; EM pair coverage inferred only |
| Exchange foreign flows KR/TW/TH/PH/ID (ASADO daily) | No Datastream evidence; academic canon uses CEIC/Bloomberg. Fix: CEIC subscription or per-exchange scrapers (sites geo-block — that's why Bloomberg carries them for you) |
| Citi Economic Surprise indices (ASADO) | Bloomberg/Citi construction; no LSEG carriage found. Roll-your-own requires the Workspace eco-release feed |
| MOVE index | Unknown; ICE-licensed, don't assume |
| Intraday bars | Datastream is EOD-only; you have no production consumer, so nothing breaks today — but the option disappears |
| BQL server-side screening/aggregation | No DSWS equivalent; client-side computation instead (usually fine given DSWS's no-history-limit) |

## 3. What switching would gain

These are real and verified:

1. **REST from anywhere.** DSWS is a web service — no Terminal, no Parallels VM, no bbcomm,
   no port-forwarding, no keepalive service, usable from cloud jobs. The entire
   OpusBloomberg connection layer (7-step connect, VM IP detection, firewall dance) is deleted.
2. **Transparent, self-checkable quota.** Hard 10M datapoints/month with `DS.USERSTATS`
   metering — vs Bloomberg's undisclosed monthly unique-security cap you can only discover by
   breaching (and a breach locks the terminal's data export for the month). Your usage fits
   comfortably: the ledger measured ~2-4k hits/day; even assuming each hist hit expands to
   dozens-to-hundreds of datapoints, that is an estimated tens-of-thousands of datapoints/day
   against a ~333k/day budget (10M/month). Estimate, not measurement — hits and datapoints are
   not 1:1.
3. **No history/frequency limits.** "There is no limit on history or frequency" (LSEG docs) —
   full-history pulls are free of the per-(security,field) hit anxiety.
4. **Databasing is permitted** on the standalone/enterprise feed licence (explicitly), vs the
   Desktop API's no-downstream-database position.
5. **Deeper macro history** (many series to the 1950s-60s) and honest EOD data model matching
   how you actually work.
6. **Cost — possibly.** Unknown until quoted. Academic site licences ran ~£31-37k (not
   comparable); aggregators put a stripped Workspace near $3.6k and full near $22k. If
   Datastream + DSWS + needed add-ons quotes under ~$15-20k, there's a real saving; nothing
   public establishes that it will.

## 4. What switching would cost

1. **PORT** — the one Terminal function you use interactively. Local-Python replacement is
   credible for you (positions pipeline already exists) but is a build, and ex-ante factor risk
   is permanently weaker.
2. **Five active pipelines lose their data as-built**: ASADO ECFC daily consensus, ASADO
   FX-vol stress layer, ASADO foreign flows, Economic Surprise Lab, Early Warning's OAS series.
   Each needs a redesign (different construction), a supplementary vendor (CEIC, WRDS,
   Lipper Flows), or retirement.
3. **Migration labor**: ~15 collectors + the BBG library rewritten against DSWS; ~2,000
   verified tickers remapped to Datastream mnemonics/RICs (your proven-tickers map — years of
   accumulated verification — restarts from zero); every gotcha relearned (the Datastream
   equivalents exist: padded-RI-after-delisting, calendar-vs-fiscal US data, CMA/TR CDS splice...).
4. **Bloomberg data already banked is safe** — the PIT Russell membership 2000-2025, priced
   13F master, ASADO panels are on disk and yours to keep using. But any *extension* of those
   series post-switch inherits the construction breaks.
5. **Product-carrier risk**: Datastream content shows no end-of-life signals (active development
   through Aug 2026, named in LSEG's AI roadmap), but it has migrated carriers twice
   (Advance→Eikon→Workspace) and DSWS sits under a legacy /eikon/ URL path. Moderate-low risk.

## 5. The decision frame

Your annual Bloomberg cost is **$31,980** (verified, Jan 2025 pricing; next increase likely
Jan 2027). The decision is really between three configurations:

- **A. Status quo** ($32k/yr): everything works, PORT included, VM hassle continues. The quota
  anxiety is mostly solvable with discipline you already have (master ledger shows huge headroom).
- **B. Full LSEG switch** (price unknown, realistically Workspace seat + Datastream add-on +
  I/B/E/S history + PMI + agency-ratings entitlements): saves the VM and maybe money, loses or
  degrades ~10 categories above, costs a quarter of migration work, PORT self-built.
- **C. Hybrid cost-cut without LSEG**: keep the Terminal (PORT + the irreplaceable tail) and
  fix the two actual pain points directly — the VM plumbing is already built and stable, and
  the quota pain is bounded by the ledger. Add WRDS (~$k) if Russell PIT beyond the banked
  panels is needed. This is the "do nothing clever" option and it's genuinely strong given the
  audit showed your usage fits comfortably inside desktop limits.

**Recommendation:** Hold the decision until two cheap actions complete:
1. **LSEG itemized quote** — the exact list to send them is in `LSEG_QUESTIONS.md` (this
   directory): Workspace seat vs standalone feed, Datastream add-on, DSWS tier, I/B/E/S full
   history, Worldscope, Lipper (TASS status in writing), PMI, FTSE Russell constituents,
   FX-vol surface product, agency ratings history, CDS entitlement.
2. **Datastream trial + the pilot checklist below.** Every ⬜/🟡 above converts to ✅/❌ in a
   day of trial access.

If the quote lands at Bloomberg-parity (plausible: Workspace full + add-ons ≈ $22k+), take
option C and stop thinking about it. If it lands under ~$15k all-in and the pilot passes CDS,
OAS-equivalent, and ETF-flows, option B becomes real — budget one quarter for migration and
accept the losses table above.

## 6. Pilot acceptance checklist (run against trial DSWS access)

Fifteen hardest series — each maps to a live pipeline. Pass = series exists, correct
construction, required history depth, retrievable via **raw DSWS** (not just Navigator).

1. Malaysia 10Y benchmark yield, daily to 2005 (ASADO generic-Govt style)
2. Turkey 10Y + Saudi 10Y yields (the GT***Y-generic cases)
3. BRAZIL 5Y CDS continuous 2005→today across the 2010 CMA/Refinitiv splice
4. ITALY 5Y CDS post-2014-definition contract, 2014-09+
5. Brazil sovereign S&P FC rating, monthly history 2006+ (expect FAIL in Datastream — confirms Workspace/DataScope need)
6. Korea calendar-2026 GDP consensus, daily or weekly history (expect monthly-at-best)
7. US CPI: actual + survey median + release timestamp for the last 24 releases (expect Workspace-only)
8. US HY OAS from 1994 — ICE BofA or iBoxx equivalent (the endangered series)
9. EWZ shares outstanding, daily history 2010+ (the ETF-flow basis)
10. Taiwan daily foreign net buying (TAFINET equivalent), 2005+ (expect FAIL → CEIC)
11. USDKRW 1M ATM vol + 25D RR, daily 2006+ via DSWS (expect separate-product wall)
12. Russell 3000 constituent list for May 1996 AND `LFRUSS3L0106` via raw DSWS (expect 2005 wall + possible DSWS wall)
13. AAPL: ROIC + report date WC05905; MSFT fiscal-June alignment check
14. AAPL FY1 EPS consensus — pull daily for a month, count distinct values (expect ~1/month)
15. WTI 2nd-month continuous series + the 12th individual contract month

## 7. Surprises worth knowing regardless of the decision

- **FRED's ICE BofA OAS series get cut to 3-year windows in April 2026** — if you keep
  Bloomberg, LF98OAS/LUACOAS become *more* valuable, not less. Verified 2026-08-27: the full
  history IS banked in Early Warning (`data/raw/bbg_hy_oas.parquet` 1994-01-31→2026-08-07,
  `bbg_ig_oas.parquet` 1990-01-31→2026-08-07, weekly-refreshed with timestamped backups).
- Your **intraday `bdib()` has no production consumer** — it's not a constraint on anything.
- Datastream carries **per-security US short interest (`SID`)** — most vendors don't.
- Your real Bloomberg bottleneck is not volume (2-4k hits/day vs 500k cap) — it's the
  undisclosed monthly unique-security cap and the desktop tether.

---

*Verification honesty: every ✅/❌ above traces to a primary source or a verified secondary in
the research files in this directory; 🟡/⬜ items are explicitly unverified and are exactly what
the pilot checklist exists to settle. The deep-research round confirmed 15 claim-groups,
killed 3, and left 5 unverified; the six follow-up agents each labeled VERIFIED vs INFERRED
in their outputs.*
