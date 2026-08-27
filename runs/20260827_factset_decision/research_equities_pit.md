# FactSet equities / PIT / estimates (deep-researcher agent, 2026-08-27)

Method: WebSearch unavailable; findings rest on FactSet's own OpenAPI-generated SDK docs (public
GitHub, FactSet-authored) + WRDS vendor page. Marketplace/Online-Assistant pages are login-gated,
so ALL history start dates except fundamentals are UNVERIFIED.

## ✅ WINS vs Bloomberg / vs the Datastream failures

**PIT fundamentals — BETTER THAN BLOOMBERG.** `/factset-fundamentals/v2/point-in-time`:
pitStart/pitEnd (omit both = full PIT history); response carries pitStart/pitEnd (null pitEnd =
current), fiscalYear/Period/EndDate, metric, value, and updateType = Preliminary|Final; request
flag RP (incl. preliminary) / RF (final only); `active` flag prevents future-dated entities.
Companion `/periods` returns "when each period's information was first published and when it was
superseded." Async batch, ids to 30,000.
→ Strictly richer than Bloomberg's single FUNDAMENTAL_PUBLIC_DATE timestamp: interval-versioned
vintages with restatement tracking native. (Datastream: ❌ separate product.)

**Estimates daily consensus — FIXES THE DATASTREAM FAILURE.** `/factset-estimates/v2/
rolling-consensus` (FY1/FY2 via relativeFiscalStart/End) and `/fixed-consensus`, startDate/endDate
with **frequency defaulting to D (daily)**; response has estimateDate, mean/median/stdDev/high/low,
estimateCount, up/down revision counts; 100-day consensus window; TargetPrice available. Global
coverage since 1999, 19,000+ active companies, 90+ countries. (Datastream: ❌ monthly snapshots.)
⚠️ INFERRED: unclear whether daily series is a stored archive or recomputed from dated detail
records — recomputation can differ from historically published consensus. Ask.

**GICS IS AVAILABLE.** `/classifications/v1/gics` returns sector/industry-group/industry/
sub-industry "from GICS Direct" with startDate/endDate/frequency (historical series). GICS-keyed
pipelines need NOT move to RBICS. (Datastream: ❌ ICB/TRBC only.) Licensing: GICS Direct is
S&P/MSCI — assume separate entitlement (INFERRED). RBICS Focus also available (6-level, monthly).

**ETF flows AVAILABLE.** FactSet Funds v3 covers mutual funds AND ETFs: `/flows` (fundFlows, raw
ccy, startDate/endDate/frequency), `/aum`, `/prices` (NAV), `/returns`, `/distributions`, `/yields`,
`/trading`. Separate FactSet ETF API = 100+ reference points; "ETF Analytics primarily US-domiciled"
(fine). Shares outstanding via /factset-global-prices/v1/shares-outstanding.
(Datastream: ❌ shares-out unresolved.) ⚠️ Flow history start + methodology (NAV-derived vs
reported) UNKNOWN; flows keyed at share-class level.

**Symbology — clean.** /symbology/v3 translates FactSet Permanent Ids ↔ CUSIP, ISIN, SEDOL,
tickers, LEI, + Bloomberg FIGI. Separate /cusip-history, /isin-history, /sedol-history,
/ticker-history each accept asOfDate and return effective start/end dates → resolves dead/retired
CUSIPs. Rate limit 10 req/s, 10 concurrent. FactSet Concordance for entity bulk matching.
⚠️ CINS handling explicitly UNKNOWN.

**Permanent identifiers**: -R regional, -L listing, -S security, -E entity; persist across symbol
changes. Entity API `active=-1` returns active AND inactive.

## ⬜ UNRESOLVED / ⚠️ RISKS

1. **Russell PIT membership** — /factset-benchmarks/v1/constituents verified, returns date-as-of
   constituents with weights + permanent ids; index families explicitly include RUSSELL and S&P.
   BUT: history depth to 1996 UNKNOWN (no public doc), and "You must be authorized for the ids
   requested" implies per-family entitlement → FTSE Russell almost certainly a separate licence
   line (INFERRED, low-med confidence). Operationally: 1 index per request, single date not range
   → ~360 calls per index for monthly 1996-2026. **Question #1 for the rep.**
2. **Delisting semantics — LARGEST SILENT-BIAS RISK.** 180,000+ active AND inactive securities
   verified; OHLC/VWAP/returns/corporate-actions/adjust options all verified. BUT no delisting-date,
   delisting-REASON (CRSP dlstcd equivalent), or delisting-return field found anywhere in public
   docs. Unverified whether a delisting return is embedded in totalReturn on the final day.
   → Demand a written answer + test extract on 20 known 2000-02 and 2008-09 delistings.
3. **Hedge-fund returns database — CONFIRMED ABSENT.** Enumerated the entire public API catalog
   (~120 SDKs): FactSet Funds = mutual funds/ETFs; Partner Funds = Fundata Canadian MFs only;
   Ownership = 13F/holdings/short interest, NOT performance. Weak lead: SPAR Engine peer-universe
   lists a 'Hedge Funds' category (entitlement-dependent) but that's manager analytics, not a bulk
   monthly-returns feed. → Separate vendor (HFR/PivotalPath/With Intelligence) or drop the item.
4. **All history start dates gated** behind my.apps.factset.com / Online Assistant. Only externally
   verified depth: fundamentals via WRDS (US/Canada from 1963-06-09, non-US from 1962-03-26) and
   estimates ("since 1999"). ⚠️ PIT-vintage depth ≠ raw-history depth — PIT archives typically start
   much later. Ask for the PIT archive start date.
5. **Throughput shape differs from Bloomberg** — benchmarks 1 index/request; Symbology 10 req/s,
   10 concurrent; Funds 10 ids/GET; Fundamentals PIT async-batch (202 → /batch-status → /batch-result).
   Budget for a queueing layer, NOT a drop-in BBG.hist_batch swap.
