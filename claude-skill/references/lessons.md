# Lessons Learned — Append-Only Log

**Convention (this is how the knowledge base learns):** whenever a Bloomberg pull fails in a
surprising way, a field/ticker behaves unexpectedly, or you discover a workaround, APPEND an
entry here — dated, with the repo it came from and the fix. Never delete entries; mark
superseded ones with `[SUPERSEDED by YYYY-MM-DD entry]`. If a lesson is big enough to change
how everyone should work, also fold it into the relevant reference file (fields.md,
proven-tickers.md, bql.md, data-catalog.md, limits.md).

Entry format:
```
## YYYY-MM-DD — short title (repo)
Symptom: …
Cause: …
Fix: …
```

---

## 2026-06-11 — Seed entries (mined from all repos during knowledge-base build)

### Connection & environment
- `bloomberg_setup()` sometimes fails on FIRST attempt (Step-7 test pull times out). Retry once
  before concluding the connection is down. (OpusBloomberg)
- The `bql` Python package only runs ON the terminal host. Over the network, use raw blpapi
  against `//blp/bqlsvc` with the EXCEL appName unlock. (Market Top)
- Cache-first design lets the main pipeline run under a repo's own venv: prefetch Bloomberg data
  under the OpusBloomberg env once, cache to parquet, then cache hits need no Bloomberg at all.
  (Market Top)
- prlctl tasklist can miss Terminal processes in another Windows session while data pulls still
  work — the live data pull is the only authoritative connectivity test. (OpusBloomberg)

### Misleading errors
- "User not authorized to use BQL" = missing `clientContext.appName="EXCEL"`, NOT an entitlement
  problem. (13F)
- FUND_HOLDINGS family via bds() returns 0 rows with NO error even for SPY — silently blocked
  over DAPI. Use BQL holdings(). (OpusBloomberg/13F)
- A "successful" multi-security response can carry per-security securityError and per-field
  fieldExceptions — iterate both or you get silent NaN frames. (community + all repos)

### Fields that lie
- `INDX_MEMBERS` + END_DATE_OVERRIDE does NOT vary by date (returns current members → silent
  survivorship bias). Use `INDX_MWEIGHT_HIST` + END_DATE_OVERRIDE for point-in-time membership;
  but its weights come back `-0.000000` — membership list only. (BloomEconomicBook, 200-week-quality)
- `CENTRAL_INDEX_KEY_NUMBER` on funds returns the vehicle's own CIK, not the 13F-filing
  manager's (0/151 agreement). Use fuzzy name matching instead. (13F)
- `DVD_YILD` not DVD_YIELD; `CUR_MKT_CAP` not MARKET_CAP; `IS_RD_EXPEND` not
  IS_RESEARCH_AND_DEVELOPMENT; `NET_INCOME` not IS_NET_INCOME. (BloombergGPT, BloomEconomicBook)
- `TRAIL_12M_EPS` has sparse history for many names — use NET_INCOME history for growth-vol
  proxies. (200-week-quality)
- `CF_PURCHSE_OF_COMMN_STOCK` (buybacks) often arrives negative — normalize with abs().
  (BloomEconomicBook)
- Taiwan 10Y (TPGBTW10) published PRICES instead of yields for 47 days in 2011 — always
  sanity-bound yields (-5, 100] and CDS (0, 10000]. (ASADO)

### Request mechanics
- `periodicityAdjustment="FISCAL"` is REQUIRED for annual fundamentals; default CALENDAR
  misaligns non-December fiscal years. (BloomEconomicBook)
- Never use a global "latest date" across tickers for fundamentals — fiscal year ends differ
  (AAPL=Sep, MSFT=Jun). Per-ticker forward-fill to the as-of date. (200-week-quality, the v1→v2 fix)
- `FieldSearchRequest` rejects a maxResults element; mnemonics are under fieldInfo.mnemonic.
  (BloomEconomicBook)
- BQL `fill=prev` is mandatory when querying calendar dates (month-ends) — without it
  weekend/holiday dates return garbage (30% of months contaminated in Market Top breadth).
- Large hist batches (500+ securities) can time out — chunk at ~100/request, 60s timeout.
  (200-week-quality)
- HistoricalDataRequest costs 1 hit per (security, field) regardless of date range — pull full
  history, not increments, when a series is new. (13F quota logs)
- `/cusip/XXXXXXXXX` prefix addressing resolves both standard CUSIPs and foreign CINS codes
  (letter prefix G/N/H/M/Y/L — 14% of 13F universe). (13F)
- INDX_MEMBERS returns "AAPL UW" style — strip exchange code, append " US Equity".
  (200-week-quality)

### Universe & survivorship
- `fundsuniv(['All','Primary'])` (~11,760 funds) vs `['Active','Primary']` (~464): use 'All'
  for any historical analysis or you bake in survivorship bias. Filter by fund_incept_dt ≤
  lookback start. (13F)
- Without point-in-time membership, index backtests are survivorship-biased — the 200-week-quality
  backtest carries this caveat; BloomEconomicBook solved it with INDX_MWEIGHT_HIST monthly pulls.

### Capacity (see limits.md for the full rules)
- Quota errors = STOP, never retry. Detect by text scan. Daily cap resets midnight US Eastern.
- ~8–10 heavy BQL pulls/day sustainable; one 11,760-fund × 5-field query ≈ 58,800 hits.
- Log every pull to an append-only quota CSV (13F/scripts/quota_log.py pattern).

### Data sources beyond Bloomberg worth remembering
- FRED's BAML OAS series (BAMLH0A0HYM2, BAMLC0A0CM) silently shrank to a ~3-year window —
  Bloomberg natives LF98OAS (1994+) / LUACOAS (1990+) are strictly better. (Market Top)
- VIX3M on Bloomberg goes back to 2002 vs 2011 on yfinance. (Market Top)
- India foreign-flow ticker FIINNET$ matches NSDL depository data exactly. (ASADO)

## 2026-06-11 — GSAB* is South Africa, NOT Saudi; EM yield-index rot (ASADO)
Symptom: ASADO's monthly Bloomberg panel carried South African 5Y/10Y/30Y yields under
Saudi Arabia for years; 8 more EM bond tickers silently returned nothing.
Cause: GSAB10YR/GSAB5YR/GSAB30YR SECURITY_NAME = "South Africa Govt Bonds ..." but the map
(and the original seed entry in this file) assigned them to Saudi Arabia. Separately,
MALAY*/THAI*/TURKBON*/PHLGB*/CHILE10/TAIBON10/SAGB10Y are all dead tickers now.
Fix: Saudi = GTSAR5Y/10Y/30Y Govt with YLD_YTM_MID; Thailand = GVTL2YR/5YR/10YR Index;
Turkey = GTTRY2Y/5Y/10Y Govt; Malaysia = GTMYR5Y/10Y Govt; Philippines = GTPHP5Y/10Y Govt;
Chile = CLGB10Y Index; Taiwan = TPGBTW10 Index. proven-tickers.md table corrected.
Rule reinforced: verify EVERY ticker's SECURITY_NAME before trusting a hardcoded map —
a per-source try/except hides dead tickers indefinitely.

## 2026-06-11 — Sovereign rating fields only live on GT***Y Govt generics (ASADO)
Symptom: RTG_SP_LT_FC_ISSUER_CREDIT etc. returned nothing for years (zero rating rows).
Cause: rating fields were requested on generic yield `... Index` tickers, which carry no
issuer rating fields; the failure is silent (BAD_FLD per security, no error raised).
Fix: pull ratings via BDP on `GT[CCY]10Y Govt` tickers (32/34 T2 countries work). Ratings
come back as STRINGS ("BBB+", "Aaa") — convert to a numeric scale before writing to a
numeric parquet column or pyarrow raises ArrowInvalid at save time, after the pull succeeded.

## 2026-06-11 — FX vol-surface ticker pattern verified for all 24 T2 pairs (ASADO)
Symptom/Need: no forward-looking FX stress data in the warehouse.
Finding: `[PAIR]V1M Curncy` (1M ATM vol) and `[PAIR]25R1M Curncy` (25D risk reversal) work
for ALL 24 T2 pairs — majors, LatAm, CEEMEA, NDF Asia (KRW/TWD/INR/IDR/PHP/MYR), and the
HKD/SAR pegs — daily history to ~2006. RR sign = base-ccy calls minus puts: flip XXXUSD
pairs (EUR/GBP/AUD) for a consistent "positive = local-currency crash premium" orientation.
Also verified: MOVE Index, DXY Curncy, BBDXY Index, CL/CO/HG/GC/NG 1st+2nd generics (2006+).
Implementation: ASADO scripts/loop/collect_market_implied_bbg.py (65 tickers, 1 hist_batch,
~20s, 387k rows backfill).

## 2026-06-11 — External-source web sweep: new gotchas + quota-free ID resolution (web research)
Finding 1 — OpenFIGI is a FREE, uncapped Bloomberg-owned API (openfigi.com/api) mapping
ISIN/CUSIP/SEDOL/ticker → FIGI/Bloomberg ticker (250 req/min with free key, 100 jobs/request).
Use it to resolve identifiers BEFORE hitting DAPI: monthly unique-security quota only burns on
the Bloomberg pull, so pre-resolving/validating tickers via OpenFIGI is free.
Finding 2 — Multi-field requests return columns in RANDOM order and silently drop invalid
columns per security — never parse positionally, always map by field name (mengjiexu.com).
Finding 3 — Unadjusted-price recipe: overrides CshAdjNormal=False, CshAdjAbnormal=False,
CapChg=False (AAPL 2014-06-09: $647 raw vs ~$20 adjusted — pdblp #56). Our BBG.hist() returns
Bloomberg DPDF-default-adjusted series; pass explicit adjustment elements when it matters.
Finding 4 — macOS has NO native DAPI: blpapi on a Mac can only reach SAPI/B-PIPE. Our
Parallels-VM bridge IS the workaround; don't waste time trying to run bbcomm on macOS.
Finding 5 — Desktop API license: data may not leave the local machine (Penn LibGuide states
the portability rule plainly) — keep pulled data in local/Dropbox pipelines, never publish raw.
Artifacts archived: references/external/ (OpenFIGI exchange-code CSV, xbbg exchange sessions,
findatapy econ/FX-vol ticker CSVs, BLPAPI 2.54 schema guide PDF, BQL fact sheets). Catalog
with URLs: references/external-sources.md.

## 2026-06-12 — BQL parameter names: yield_type/duration_type/spread_type NOT type= (sbctreasury/bloomberg-mcp)
Symptom: BQL queries using `yield(type=ytw)`, `duration(type=modified)`, `spread(type=oas)`
  either error silently or give wrong results.
Cause: The correct parameter names are `yield_type`, `duration_type`, `spread_type`. Bloomberg's
  error messages don't name the bad parameter — you just get a parse error or no data.
Fix:
  - `yield(yield_type=YTW)` — types: YTW, YTM, YTC, YTP, CON, CUR, AVL
  - `duration(duration_type=modified)` — types: Spread, Modified, Macaulay, Effective
  - `spread(spread_type=OAS)` — types: I, Z, ASW, OAS, BMK, G
  - `bondsuniv(Active)` — must be LOWERCASE `bondsuniv`, no quotes on `Active`, no named params;
    filtered queries go in the `filter()` clause
  - `rating(source=SP).source_scale <= 4` — rating comparisons use NUMERIC `.source_scale`,
    NOT string comparison like `>= 'BBB-'` (string comparison silently fails)
Reference: sbctreasury/bloomberg-mcp tests/07-09 and references/fixed-income/universe-screening.md
Full catalog of verified patterns: references/bql-extended.md

## 2026-06-12 — sbctreasury/bloomberg-mcp integrated into knowledge base
Finding: GitHub repo `sbctreasury/bloomberg-mcp` (MIT) contains 17 BQL reference files and 27
  verified test queries covering equity, fixed income, credit, CDS, returns, curves, and funds.
  Most valuable content: verified parameter names (above), CDS via BQL (`cds()` function +
  `cds_spread()`), curve analytics (`curveMembers()`, `rate()`, `interpolation()`, `regression()`),
  ratings new data model (19 CRAs, `.source_scale` numeric filter, historical back to 2007),
  total return and return series analytics, full BQL function catalog (50+ functions), and
  issuance/market-sizing fields (`amt_issued`, `market_classification`, `rtg_sp_initial`).
  Also found: curve tickers (YCGT0025=US Treasury I25, YCGT0022=UK, YCGT0016=Germany,
  BVSC0075=USD Corp BBB BVAL, YCSW0490=USD SOFR), BVAL curve family (BVSC*), and the
  `curve_strategy()` function for spread/butterfly/box strategies.
Action: Added references/bql-extended.md; added pointer to bql.md; added row to SKILL.md table.

## 2026-06-12 — Historical sovereign ratings: rating() needs issuerof(), CDS contracts are the best anchors (ASADO)
Symptom: `get(rating(source=SP)) for(['GTBRL10Y Govt'])` returns null value; rating on a resolved
  individual bond is capped at that bond's issue date (short history).
Cause: GT generics are index-like securities with no rating of their own, and bond-level ratings
  start at issuance. The issuer entity carries the full agency history.
Fix: `get(rating(source=SP, dates=range(-20Y,0D, frq=M))) for(issuerof('<anchor>'))`
  - Best anchor = the country's 5Y CDS contract (e.g. `MEXICO CDS USD SR 5Y Corp`,
    `REPSOU CDS USD SR 5Y D14 Corp`): resolves to the sovereign issuer with full
    foreign-currency S&P/Moody's/Fitch history (typically 2015+, Moody's 2017+ over BQL).
  - Fallback = `GT[CCY]10Y Govt` for DM countries without liquid CDS (works for
    AUD/CAD/CHF/DKK/EUR-bloc/GBP/JPY/SGD/USD etc.).
  - Some local-currency GT generics resolve to NO issuer entity at all (Mexico, South Africa,
    Turkey) — CDS anchor is mandatory there. Saudi via SAUDI CDS (the GTSAR generic resolves
    to a Sukuk program entity with no ratings). Hong Kong: no usable anchor at all.
  - Moody's gaps return the string 'N.A.' — drop before mapping to numeric scale.
  - BQL response parsing over raw blpapi: the RESPONSE message's messageType IS `result`;
    payload = `json.loads(msg.asElement().getValueAsString())`. Dates come tz-aware (UTC) —
    `tz_localize(None)` before pandas to_period().
Working collector: ASADO `scripts/loop/collect_sov_ratings_bql.py` (99 series, 33 countries).

## 2026-06-12 — FX forward tickers: PX_LAST on [ROOT]3M Curncy is the OUTRIGHT, not points (ASADO)
Finding: For both deliverable forwards (EUR3M, JPY3M, ...) and NDFs (BCN3M=BRL, KWN3M=KRW,
  NTN3M=TWD, IRN3M=INR, IHN3M=IDR, MRN3M=MYR, PPN3M=PHP, CHN3M=CLP), `PX_LAST` returns the
  outright forward rate in the same quote convention as spot — NOT forward points. Annualized
  3M carry = (fwd/spot − 1) × 4 × 100, with a sign flip for USD-base pairs (USDXXX) so positive
  always means local rates above USD. Verified cross-section economically correct
  (TRY ~+34%, BRL ~+9%, CHF ~−4%, HKD/SAR pegs ≈ 0). USDDKK forward exists even though
  Denmark has no options surface. The findatapy fx-forwards grid's ROOTS are good.

## 2026-06-12 — ECO surprise fields work over BDH; findatapy GDP tickers mostly dead (ASADO)
Finding: `ACTUAL_RELEASE` and `BN_SURVEY_MEDIAN` pull full history via plain BDH on ECO release
  tickers (no NEWS/ECO terminal scrape needed). Survey medians generally start ~2015.
  The findatapy all-econ grid is reliable for CPI YoY / unemployment / Markit PMI tickers, but
  its GDP tickers are nearly all dead or renamed — probe live before trusting. Rebuilt GDP map
  (17 countries with BOTH fields) lives in ASADO `scripts/loop/collect_eco_surprise_bbg.py`.
  Notable: Poland unemployment = `POUER Index` (UMRTPL dead); no survey-carrying GDP release
  ticker exists for CA/CL/DK/IN/IT/NL/PH/CH/TW/TH/TR; no survey unemployment for DK/FR/ES/TH/TR.

## 2026-06-12 — 1Y CDS by tenor substitution; 2Y govt generics; GEBR2Y is dead (ASADO)
Finding: Replacing `5Y` with `1Y` in a verified 5Y CDS ticker string yields a quoted 1Y contract
  for 18 of 20 ASADO CDS countries (exceptions: Poland, Vietnam — no 1Y quote). The 5Y−1Y slope
  inverting = imminent-distress pricing. 2Y govt generics follow the same families as 10Y
  (GT[CCY]2Y Govt with YLD_YTM_MID, GDBR2/GJGB2/GACGB2-style `* Index` with PX_LAST). Brazil's
  `GEBR2Y Index` is DEAD — use `GTBRL2Y Govt` + `YLD_YTM_MID`.

## 2026-06-12 — Deep-research sweep #2: BSRCH service, intraday RTH-only TRADE bars, override gotchas (web research)
Finding 1 — BSRCH (saved SRCH searches + BI templates) runs over `//blp/exrsvc` with an
`ExcelGetGridRequest`, NOT //blp/refdata. Domain="FI:SRCHEX.@COCO" style; overrides LIMIT
(set ~20000 to avoid ReachMax truncation) and BIKEY (for BI: templates). This is the ONLY
API route to fixed-income/commodity SRCH results. Reference impl: polars-bloomberg bsrch().
Finding 2 — IntradayBarRequest with eventType=TRADE returns REGULAR-HOURS bars only; for
pre/post-market you must pull BID/ASK event types (and they're slow, >10s). One security per
request — no batch form. Bar timestamps come back in UTC.
Finding 3 — Override gotchas: date override values must be YYYYMMDD strings (ISO dashes fail);
REFERENCE_DATE on Curncy = as-of-date BDP; MLI_DATE on ML/ICE index tickers = point-in-time
index analytics (e.g. MLI_OAS history) via repeated BDP — a backdoor history for fields with
no BDH series; EQY_FUND_CRNCY + CRNCY_ADJ_PX_LAST = currency-converted price in one call.
Finding 4 — Libraries worth copying from: MarekOzana/polars-bloomberg (modern, bsrch+bdib+bql
typed parsing) and matthewgilbert/blp (beqs with PiTDate, services map).
Artifacts: external/pdf/blpapi-core-developer-guide.pdf (v1.6 2016 — §13 intraday, §15.7 BEQS).
Updated: data-catalog.md (BSRCH section, intraday gotchas, override examples), external-sources.md.

## 2026-06-12 — Deep-research sweep #3: futures roll-ticker construction, BQL axes/segments/screenresults, BQL field-popularity parquet (web research)
Finding 1 — Bloomberg custom-roll futures term-structure ticker format decoded:
`<root> <N> <roll_type>:<roll_days><roll_months>_<roll_adjustment> Comdty`
(e.g. `C 5 A:00_0_N Comdty`). Roll types A/B/D/F/N/O/R, adjustments D/N/R/W. Plain CL1
follows the terminal's GFUT defaults — pin the roll explicitly in production. Source:
pullit futures_ticker() + BBGsymbols rolls dataset; Terminal: GFUT<GO>, DOCS #2072138<GO>.
Finding 2 — BQL verified patterns from polars-bloomberg docs: axes() returns live dealer
axes with BID/ASK depth+size columns (FI liquidity); screenresults(type=SRCH,
screen_name='@COCO') runs a saved SRCH *inside* a BQL for() (composable with filter and
analytics — distinct from the //blp/exrsvc BSRCH grid route); segments() for segment-level
fundamentals with fpt=q / fpr=range(2023Q3,2024Q3) quarter literals; group(by=[...]) takes
a list of computed keys (year(maturity())) — the HY maturity-wall pattern.
Finding 3 — BQL response shape: one table PER get-item, joined on ID (+DATE). Each table
carries its own secondary columns (REVISION_DATE, AS_OF_DATE, PERIOD_END_DATE, ORIG_IDS).
Finding 4 — Archived bql_data_items.parquet (2,500 most-used BQL data items with usage
weights, from sbctreasury) — offline BQL field discovery without burning a field search.
Artifacts: external/bql_data_items.parquet, external/pdf/ice-futures-on-bloomberg.pdf.
Updated: data-catalog.md (Comdty roll construction), bql-extended.md (axes/segments/
screenresults/response-shape), external-sources.md.

## 2026-06-12 — Deep-research sweep #4 (Gemini Deep Research merge): credit-index tickers, BQL response-size fix, new repos
Finding 1 — BQL "Error: Response for px_last is too large" on big universes (e.g. Russell
2000 members) is mitigated by wrapping the item in group(): get(group(px_last)) aggregates
server-side and compresses the series footprint below the cap.
Finding 2 — Credit index ticker grammar (UNVERIFIED candidates, added to proven-tickers.md):
ITRX EUR CDSI GEN 5Y Corp / CDX IG CDSI GEN 5Y Corp / S<n> for specific series; single-name
corporates follow the same grammar as our verified sovereign CDS tickers (MS CDS USD SR 5Y
CBVAL Corp). Corp/Curncy keys sometimes interchangeable for credit indices (ITRXEBE Curncy).
Finding 3 — Quota heuristics corroborated: ~5,000 rows × 40 cols per batch community rule;
a monthly-cap breach can lock data export for ALL users on the terminal for the month.
Finding 4 — New reference repos: ArturSepp/BloombergFetch (vol-surface, futures-curve,
dividend-history pull patterns with corporate-action handling); kieranjwood/deepm (validated
50-asset macro ticker map + transaction-cost matrices in CSV).
Note — Gemini's ECO country-prefix table (CN=Canada, MM=Mexico) CONFLICTS with our verified
CPI/GDP maps (CA*, MX*) — not adopted; the verified per-series maps in proven-tickers.md and
ASADO collect_eco_surprise_bbg.py remain authoritative. Same-day parallel ASADO session
independently verified FX NDF roots ([ROOT]3M Curncy), 1Y CDS tenor substitution, and ECO
ACTUAL_RELEASE/BN_SURVEY_MEDIAN history — superseding the web-sourced versions of those.
Artifact: full Gemini DR report archived at external/gemini-dr-bloomberg-sources-2026-06-12.md.

## 2026-06-12 — Deep-research sweep #5: tasvc studyRequest element paths, subscription conflation, BQL GitBook archived (web research)
Finding 1 — //blp/tasvc studyRequest exact element paths extracted from xbbg's live-tested
Rust example (crates/xbbg-core/examples/tasvc.rs): priceSource.securityName,
priceSource.dataRange.historical.{startDate,endDate,periodicitySelection}, and one
studyAttributes.<study>StudyAttributes group per indicator (smavg: period+priceSourceClose;
rsi: period+priceSourceClose). Now in data-catalog.md as a copyable shape.
Finding 2 — Real-time subscriptions (//blp/mktdata) accept an `interval=N` option per
subscription → Bloomberg conflates ticks into N-second summary updates server-side. The
throttle for any future streaming work (SO 78348446).
Finding 3 — Mao GitBook is agent-queryable: GET <page>.md?ask=<question> returns an answer
with excerpts. Archived the BQL pages offline (external/bql-gitbook/) + the general BQL
FactSheet PDF.

## 2026-06-12 — Deep-research sweep #6: services-map toml, BDH many-fields gotcha, docs sync (web research)
Finding 1 — xbbg's `defs/bloomberg.toml` is a maintained machine-readable master map of ALL
Bloomberg service URIs + operations (archived as external/xbbg_bloomberg_services.toml).
New services catalogued from it: //blp/mktvwap (real-time VWAP), //blp/mktbar (streaming
OHLC bars), //blp/mktdepthdata and //blp/mktlist (both B-PIPE-only — NOT reachable over our
DAPI bridge; don't waste time trying). Also confirms curveListRequest/govtListRequest on
//blp/instruments. Our archived xbbg exchanges.toml is still current (diff-verified).
Finding 2 — BDH with many fields (>~12) + long history can silently return NA for a subset
of fields (Rblpapi #235; field count × history length interaction). Keep BDH field counts
small per request when pulling long history — matches our 1-field hist_batch design.
Finding 3 — Docs synced: CLAUDE.md + README.md knowledge-base sections now list
bql-extended.md, external-sources.md, and the new artifacts.

## 2026-06-12 — API-native research pass #1: every probed capability WORKS over the DAPI bridge (OpusBloomberg, live audit)
Run: research/bloomberg_discovery.py (~45 hits + 5 BQL queries). All results in
outputs/discovery/discovery_results.json. Verdicts:
1. BQL over //blp/bqlsvc with EXCEL unlock — ALL probes OK through the Parallels bridge:
   cds('JPM US Equity', tenor=5Y); axes() with bondsuniv filter; calendar(type=
   ECONOMIC_RELEASES) for('US Country'); curveMembers(['YCGT0025 Index']); and the
   get(group(px_last)) big-response fix on members('RAY Index') (3000-name universe).
2. BSRCH via //blp/exrsvc ExcelGetGridRequest — WORKS over the bridge (FI:SRCHEX.@COCO,
   LIMIT override). First confirmed use through this setup.
3. //blp/instruments curveListRequest/govtListRequest/instrumentListRequest — all WORK
   over DAPI. curveListRequest returns curve ticker + description + country + currency +
   curveid + type: a systematic curve-discovery engine (sample: outputs/discovery/
   curve_list.csv). Note: maxResults capped the reply at 10 — paginate/raise for harvests.
4. CategorizedFieldSearchRequest harvested 1,795 field records from ONE searchSpec
   ("credit default swap") including per-field override ID lists — a full ~24k-field
   catalog harvest is feasible and costs no data quota.
5. Candidate audit verdicts (promoted into proven-tickers.md):
   - CDX/iTraxx all ALIVE incl. GEN and S<n> forms and the ITRXEBE Curncy alias.
   - ⚠️ CDX HY quotes in PRICE points (108.25), not spread bp — don't mix conventions.
   - ⚠️ Single-name CDS roots ≠ equity tickers sometimes: JPM CDS USD SR 5Y D14 Corp is
     INVALID (root is JPMCC). Use field CDS_SPREAD_TICKER_5Y or BQL cds() to resolve.
   - Custom-roll futures grammar VERIFIED: CL1 R:03_0_N Comdty and C 5 A:00_0_N Comdty
     both resolve (Generic 1st/5th with explicit roll params).
   - CME FX futures roots ECA/JYA/BPA/ADA all ALIVE.
   - BFIX guess EURUSDT150 BFIX Curncy INVALID — format still unknown.
6. Field gem discovered in the apiflds sample: CDS_SPREAD_TICKER_5Y (String) returns an
   issuer's 5Y CDS ticker — programmatic issuer→CDS resolution without guessing roots.

## 2026-06-12 — API-native research pass #2: full field catalog + curve catalog harvested (OpusBloomberg, live)
Run: research/bloomberg_harvest.py (metadata-only, ZERO data-quota cost, ~25 min).
Finding 1 — //blp/apiflds CategorizedFieldSearchRequest swept with ~80 searchSpecs yields
57,126 UNIQUE FIELDS (227,646 field×category records, 2,034 categories; 177k records carry
the per-field override ID lists). Far beyond the "24,000+" public estimate. Archived as
external/bloomberg_field_catalog.parquet — field discovery is now offline-first (fields.md
has the lookup snippet). Rebuild/refresh any time: it's quota-free.
Finding 2 — //blp/instruments curveListRequest swept over 34 T2 countries + 9 curve-type
keywords yields 1,555 unique curve tickers across 74 countries (sovereign actives YCGT*,
BVAL BVIS*/BVSC*, swap YCSW*, muni, credit, inflation) with country/currency/curveid.
Archived as external/bloomberg_curves_catalog.csv — feeds BQL curveMembers() directly.
Finding 3 — Union-of-many-overlapping-searchSpecs is the right harvest pattern: each spec
returns a capped result set, but ~80 broad+narrow specs converge on the full catalog.

## 2026-06-12 — Field catalog enriched: override IDs self-resolved to mnemonics (OpusBloomberg)
The harvested catalog's `overrides` column holds field IDs (RN431-style); since override IDs
ARE field IDs, a self-join resolves them: new `override_mnemonics` column added to
external/bloomberg_field_catalog.parquet. Example: BEST_EPS → BST_BRK_PD_OVR;
BEST_CONSENSUS_STAT_OVERRIDE; BEST_FPERIOD_OVERRIDE; EQY_FUND_CRNCY;
BEST_DATA_SOURCE_OVERRIDE; BEST_CONSOLIDATED_OVERRIDE; BEST_REVISION_INTERVAL_OVERRIDE.
For ANY field, the accepted overrides are now readable by name, offline.
Process gotcha: `conda run python << heredoc` silently runs NOTHING (stdin not passed) and
exits 0 — always use a script file with conda run. (Cost us one phantom "successful" run.)

## 2026-06-12 — API-native research pass #3: govt issuer-root map enumerated (OpusBloomberg, live)
govtListRequest (//blp/instruments) enumerated 1,515 govt bonds across the T2 universe
(metadata-only). Key extract added to proven-tickers.md: the issuer ROOT per country for
local-currency bonds (ACGB/FRTR/DBR/UKT/JGB/BTPS/SPGB/SAGB/THAIGB/...), international
bonds (BRAZIL/CHILE/TURKEY/KSA/...), and linkers (UKTI/SGBI/SPGBEI/MUDI/SACPI/TII/BNTNB).
Gotchas: Germany splits by maturity bucket (DBR=Bund, OBL=Bobl, BKO=Schatz); US notes/bonds
root is just "T", bills "B"; govtListRequest returns individual bonds (parseky like
"YR152043 Corp"), NOT generics — the root is in the `ticker` element.

## 2026-06-12 — API-native research pass #4: catalog mining + live field tests (OpusBloomberg)
Mined the 57k-field catalog thematically, live-tested top candidates (~15 hits):
- ETF_SH_OUT_TICKER ✅ (SPY→SPYSO: BDH-able shares-outstanding series ticker — resolver
  fields are a pattern: see also CDS_SPREAD_TICKER_5Y).
- ETF_IMPLIED_LIQUIDITY ✅ live on SPY.
- FOREIGN_INV_NET_AMOUNT/_TOTAL_BUYS/_TOTAL_SELLS ✅ on TAIWAN stocks only (TSMC verified;
  None on Korea stocks and on indices) — per-stock foreign flow, new capability vs ASADO's
  exchange-level aggregates.
- AGGREGATED_FUND_FLOW value None but _DATE populates — override/entitlement question, open.
- IMPLIED_BORROW*, EBITDA_SURP* — None on tested names over this setup; don't assume access.
Mining gotcha: regex "axe" matches "tAXEs" — descriptions need word boundaries.

## 2026-06-12 — API-native research pass #5 (final): closures + BSRCH BI-domain confirmation (OpusBloomberg)
1. AGGREGATED_FUND_FLOW: CLOSED as dead over this setup — None via BDP and BDH on SPY, None
   on FCNTX, no documented overrides in the 57k catalog. `FUND_FLOW` is the working field
   (FCNTX verified: −1541.77).
2. BFIX fixing-ticker format: NOT discoverable via instrumentListRequest (name search only
   surfaces an ETF coincidentally named BFIX). Needs Terminal BFIX<GO>/FXFM — remains a
   known gap; don't retry via API.
3. BSRCH example domains: `comdty:weather` (overrides location=KNYC, model=actuals) returns
   356 records of station observations (temp/wind/humidity columns) — the BI grid layer is
   fully functional over the bridge. `COMDTY:NGFLOW` responds but 0 records without
   pipeline-specific overrides.
Loop conclusion: passes now yield closures, not capabilities — in-Bloomberg research loop
ended at the drop-off point. 5 API-native passes total; ~90 quota hits all-in.

## 2026-06-12 — Global-equities loop (4 iterations, live): universe sized, MSCI wall, listing fields, JSON-string gotcha (OpusBloomberg)
New reference file: references/global-equities.md. Headlines:
1. ⚠️ **blpapi 3.25 bqlsvc gotcha: msg.toPy() on the `result` message returns a JSON STRING,
   not a dict** — json.loads() it. isinstance(py, dict) checks silently swallow ALL results
   (cost us three phantom-empty runs before diagnosis). bql.md parsing note predates this.
2. CORRECTION to today's earlier "pass #1" entry: the five BQL probe "OK" verdicts were
   vacuous (unparsed payloads). Now re-verified WITH data: cds_spread=41bp (JPM 5Y);
   axes=21 SEB bond rows; calendar=44 US releases; curve 5Y=4.212; group(px_last) on
   RAY=2,899 rows. All genuinely work.
3. equitiesUniv(['active','primary']) = 99,102 equities / 169 countries (one cached BQL
   count; per-country CSV archived at external/equities_by_country.csv).
4. **MSCI constituents are a licensing wall over DAPI**: members('MXWD'/'MXEF') →
   "No data available" (current AND PIT), INDX_MEMBERS → 0 rows silent. S&P + Russell PIT
   membership verified working (SPX 503 today / 502 @2015-06-30).
5. Listing-mechanics fields all verified: ID_MIC_PRIM_EXCH, COMPOSITE_EXCH_CODE,
   EQY_PRIM_SECURITY_TICKER/_COMP_EXCH, ADR_UNDL_TICKER + ADR_SH_PER_ADR (TSM US → 2330 TT,
   5:1). BRK/A slash form works as-is. Istanbul DOES have composite code TI (refutes a
   community claim in external-sources.md links).

## 2026-06-12 — Global-equities loop addendum: index-membership wall is MSCI-ONLY
FTSE (UKX=100), STOXX (SX5E=50), Nikkei (NKY=225), TOPIX (TPX=1,639) all return members via
BQL — only MSCI is blocked. TOPIX at 1,639 members ≈ a free all-Japan universe; broad local
indices are the MSCI-free route to global coverage. global-equities.md table updated.

## 2026-06-12 — Fundamentals coverage map: the global equity universe is ~45% non-operating listings (OpusBloomberg, live)
Three heavy cached BQL queries over equitiesUniv(['active','primary']) (99,102 names):
55.4% have revenue data, 33.0% have a PE. The shortfall decomposes into loss-makers
(rev-but-no-PE) and universe pollution: Ireland 2.9% / Luxembourg 2.2% rev coverage (fund
domiciles), Brazil 7.6% (BDR depositary receipts), US 36.8% (OTC shells/SPACs/trusts).
Cleanest universes: Vietnam 98%, Japan 88%, India 86%, HK 84%, Taiwan 82%.
Rule: always filter dropna(sales_rev_turn()) or security type into equitiesUniv screens.
Per-country table: external/fundamentals_coverage_by_country.csv; analysis in
global-equities.md. BQL compute note: each universe-wide count took ~1-2 min; three such
queries is a comfortable single-session load, well inside the ~8-10/day envelope.

## 2026-06-18 — Account-wide block: "Workflow review needed" (LIMIT / -4002 / WORKFLOW_REVIEW_NEEDED)
While probing intraday bars for an SMT backtest, EVERY request — including a plain
`AAPL US Equity` `PX_LAST` — failed with:
`category=LIMIT subcategory=WORKFLOW_REVIEW_NEEDED code=-4002 message=Workflow review needed. [nid:23926]`
The session/connection itself was healthy (starts in 0.4s, //blp/refdata opens fine) — this is
an ACCOUNT-WIDE data gate, not ticker/strategy specific, so no code change works around it.
`-4002` is the limit/cap family (see limits.md). The `WORKFLOW_REVIEW_NEEDED` subcategory was
new (undocumented before today). Per the FAIL-IS-FAIL/quota policy: STOP, do NOT retry — a LIMIT
breach deepens on retry. Resolution is TERMINAL-SIDE, not Python: check the Terminal for a
review/acknowledgment popup; `IAM<GO>`/`DAPI<GO>` for API entitlement status; chat the help desk
with the nid (here nid:23926) so they can look up the exact block; if it's the monthly
unique-securities cap it clears on the 1st. Until cleared, NO data pulls of any kind succeed.

## 2026-07-05 — Industrial Production YoY: guess-the-ticker fails, instrument search + recency-check wins (ASADO regime_factor_selection)
Task: resolve monthly IP-YoY tickers for all 34 T2 countries (PRD Regime-Conditional
Factor Selection §2.1). Full verified map now in proven-tickers.md.
Three lessons, each cost a wasted probe round:
1. GUESSING PATTERNS IS ~50% AT BEST. The `[CC]IPIYOY Index` pattern (from the CPI-YoY
   code map) resolved only ~7/29 to-discover countries; IP release tickers are far more
   idiosyncratic than CPI (BZIPYOY%, POISCYOY, VOPIMFGY, SRINGINY, TUIOWDYY, THMPIN2Y…).
   The fix that worked: `//blp/instruments` `instrumentListRequest` with
   `query="<Country> Industrial Production"` + `yellowKeyFilter=YK_FILTER_INDX`, read the
   descriptions, pick the headline total-YoY line. Metadata search is QUOTA-FREE — always
   prefer it over burning ref-probes on guessed tickers. (bbg.py doesn't wrap it; open the
   service on `bbg.session` directly: `openService("//blp/instruments")`, parse the
   `results` array's `security`/`description` elements.)
2. STALE TICKERS RETURN A FROZEN PX_LAST WITH NO ERROR. `NEIPIYOY` (NL, dead 2003),
   `THMPIYOY` (TH, dead 2010), `TUIPIYOY` (TR, dead 2009) all resolved with a
   plausible-looking recent-ish PX_LAST and a valid NAME — but their history ENDS years
   ago. A snapshot ref() cannot detect this. Fix: after name/px validation, pull the
   history and reject if `max(date) < recency_floor` (used 2024-06). This flipped 3 false
   accepts into correct rejects → forced finding the live replacements (EUIPNLYY, THMPIN2Y,
   TUIOWDYY).
3. NAME truncates to ~30 chars: Korea `KOIPIYOY` → "South Korea IP-Mining/Manufact" — a
   keyword filter requiring "MANUFACTURING" wrongly rejected a known-good series. Match
   short stems (MANUFACT, MINING). Also: `EHIU[iso2]Y` = uniform cross-country "IP
   Historical YoY" but ANNUAL (~27 pts); `ECIU[iso2]` = FORECASTS not actuals. Australia
   genuinely has no monthly IP (ABS publishes quarterly) — AUIPMUY is annual; honest
   attrition, not a lookup failure.

## 2026-07-06 — policy-rate tickers: 4 dead, alternates verified; MONTHLY periodicity trap (T2 Factor Timing Fuzzy)

- DEAD tickers from the proven policy-rate map: `PORTEFCT` (Poland), `PPCBKRPO` (Philippines),
  `TABIRATE` (Taiwan), `TRINT1W` (Turkey) — all return empty history (not security errors).
  Verified alternates: Poland `POREANN Index` (NBP reference rate announce, 2000+),
  Philippines `PPCBON Index` (BSP overnight, 2000+), Taiwan `TWBR Index` (base rate, 2003+),
  Turkey `TUBR1WRA Index` (1-week repo announce, 2010+). `TAREDSCR`/`PHCBIRAT` are invalid.
- ⚠️ **MONTHLY periodicity silently drops months with no print for event-driven series**
  (policy rates print only on decision days): `FDTR Index` MONTHLY returned 226 of 317
  months while DAILY has the full history. For policy rates / any sparse series, pull
  DAILY and resample('MS').last().ffill() yourself.
- Fix location: "T2 Factor Timing Fuzzy/Experiments Return Ideas/pull_short_rates_bbg.py".

## 2026-07-12 — ECO_RELEASE_DT is BDH-able (release-day stamping unlocked); CESI entitled; global futures generics verified (Economic Surprise Lab probe)
Finding 1 — `ECO_RELEASE_DT` pulls FULL HISTORY via plain BDH on ECO release tickers, one
  release date per observation period (NFP TCH Index: 354 rows 1997+; CPI YOY Index: 285 rows
  2002+, value format `YYYYMMDD.000000`). Combined with ACTUAL_RELEASE + BN_SURVEY_MEDIAN this
  gives (reference period, first print, consensus, release date) per observation — everything
  needed to stamp surprises on the day they hit the tape. `ECO_RELEASE_TIME` /
  `ECO_FUTURE_RELEASE_DATE` work as ref snapshots for the NEXT release (intraday timestamp).
Finding 2 — ACTUAL_RELEASE and BN_SURVEY_MEDIAN history on US majors goes far deeper than the
  "~2015" rule of thumb: NFP survey 1997+, CPI YOY survey 2003+. The 2015 floor applies to
  smaller-country series, not US headline releases. NOTE: ACTUAL_RELEASE returns
  "BAD_FLD: Field not applicable" on a ReferenceDataRequest — it is a HISTORY-ONLY field;
  BAD_FLD on ref does NOT mean the field is dead.
Finding 3 — Citi Economic Surprise Indices are entitled on this terminal: CESIUSD, CESIEUR,
  CESIEM, CESIG10, CESICNY Index all live, daily history from 2003-01-01 (~6,050 rows).
Finding 4 — Global bond/equity futures generics all resolve with daily history 2000+:
  TY1/TU1 (UST 10y/2y), RX1 (Bund), JB1 (JGB), "G 1" (Gilt — note the space), XM1 (AU 10y),
  CN1 (Canada 10y) Comdty; ES1, VG1 (EuroStoxx), NK1 (Nikkei/OSE), HI1 (Hang Seng),
  PT1 (TSX 60) Index. (Session: eco_surprise_probe.py, scratchpad, 2026-07-12.)

## 2026-07-15 — Aggregate/market-wide short interest: found via //blp/instruments search, not the field catalog
Symptom: user wants to replicate Rapach-Ringgenberg-Zhou (JFE 2016) aggregate short-interest
  return predictor; field catalog only surfaces per-security fields (SHORT_INT,
  SHORT_INT_RATIO, SI_PERCENT_EQUITY_FLOAT — all semi-monthly, exchange-sourced, proven
  elsewhere). No aggregate ticker appears in `bloomberg_field_catalog.parquet` because that
  catalog is FIELDS only — aggregate series live as INDEX securities, invisible to field search.
Fix: query `//blp/instruments` `instrumentListRequest` with `yellowKeyFilter=YK_FILTER_INDX`
  and free-text like "SHORT INTEREST", "US SHORT INTEREST", "NYSE SHORT INTEREST" — this is
  the SECF<GO> equivalent and is how you find index-level series the field catalog can't show.
Verified live (conda env, 2026-07-15):
  - `SIUSTOTL Index` "Short Interest Total US Market" — semi-monthly, 2008-01-15 to date (440
    obs), NYSE+NASDAQ combined aggregate short interest level. Companion series:
    `SDUSTOTL Index` (days-to-cover ratio) and `SFUSTOTL Index` (% of float), same coverage —
    this trio is the direct Bloomberg analog of the paper's EWSI/SII.
  - `NYSINYSE Index` "NYSE US Short Interest Mid-Month" — MONTHLY, 1991-01-31 to date (426
    obs, still live) — 35-year NYSE-only aggregate, longest history found. Companion
    `NYSIPRTS Index` = NYSE SI as % of total shares out.
  - `NASINASD Index` / `NASIR Index` (NASDAQ short interest / ratio) — DEAD, stopped
    2012-03-31. Do not rely on for current data.
  - `CIEQUSSI Index` "Citi US Short Interest Equity Index" — near-daily (3,351 obs),
    2013-02-05 to date, rebased to 100 — a constructed positioning index, not raw SI, but the
    only sub-monthly US aggregate proxy found.
  - `GSPESHRT Index` "EU Short Interest" (Goldman) — near-daily, 2016-02-01 to date (2,728
    obs) — EU equivalent of CIEQUSSI.
  - S&P/Markit `DX_SHORT_INTEREST_*`, `DX_SI_*`, `DX_BROKER_SI_*`, `DX_SUPPLY_SI_*` fields
    (daily securities-lending-market short interest, the modern successor to the "Data
    Explorers" database the RRZ paper cites in its own footnote 10) exist in the field catalog
    but return `None` on AAPL — **not entitled** on this Bloomberg subscription. Worth
    re-checking if the S&P Global Market Intelligence add-on is ever licensed; would give a
    DAILY per-security short-interest series, materially better than the semi-monthly
    exchange-reported SHORT_INT.
  - No exchange-published aggregate short-interest series exists for non-US markets (checked
    EU/UK/Japan/HK/Canada/Korea/China/Asia queries) — most exchanges outside the US (and
    Taiwan, per proven-tickers.md) don't disclose short interest at all. `MIJPSHRT`,
    `MIGBSHRT`, `CIGFASIJ`/`CIGFARSJ` (per-country Citi/MLP short-interest baskets) all
    resolved in the instrument search but are **not resolvable securities** on this API
    subscription (Unknown/Invalid Security) — likely gated behind a different entitlement.
    Practical non-US proxy: per-country-ETF `SHORT_INT` (already proven in proven-tickers.md
    for country ETFs, e.g. EWJ/EEM both return full semi-monthly history back to 2020+; INDA
    returned empty — check per-ETF before relying on it).

## 2026-07-15 — External-source rot found while planning Early Warning data pulls (Early Warning)
- Yale `econ.yale.edu/~shiller/data/ie_data.xls` is a ZOMBIE: HTTP 200 but frozen at Sept 2023
  (this is why Market Top's CAPE cache stalled at 2023-10). Live file = the `img1.wsimg.com/...ie_data.xls`
  CDN link embedded in shillerdata.com's homepage; hash rotates, so re-scrape the page each pull
  and verify latest month ≤2 months old.
- Wilshire 5000 is fully DELISTED from FRED (WILL5000PR/IND and all successors gone; catalog search
  returns zero). Buffett indicator: use NCBEILQ027S/GDP (reproduces the published Fed-based ~219%);
  BBG W5000/WCAUUS Index are untested candidates for an intra-quarter numerator.
- FRED BAML OAS 3-yr truncation now ACTIVE (obs start 2023-07-17) — confirms the earlier lesson;
  FRED usable append-only, history stays Bloomberg LF98OAS/LUACOAS.
- Nasdaq Data Link and Stooq are now behind JS challenges (Incapsula / proof-of-work) — not
  scriptable via curl at all, regardless of API key. Do not plan pipelines on them.
- Polygon key in .env.txt: hard 2-year lookback wall (403 past it) + aggressive throttling.
- Richmond Fed SOS is directly downloadable (sos_recession_indicator.xlsx, needs browser UA);
  Chicago Fed's own NFCI CSV is a ~11-week-stale snapshot — FRED NFCI is primary.

## 2026-07-26 — Corporate-access / analyst-day events are NOT on the API; filings aren't either (AnalystDays)
Probing whether the Cabrera-Kolokolova-Zhang "Analyst/Investor Days as a Trading Signal" paper is
replicable from Bloomberg alone. Verified against a live Terminal, NVDA US Equity, 2015 window.
- **There is no analyst/investor-day event history over BLPAPI.** `//blp/apiflds` FieldSearchRequest
  for "investor day", "analyst meeting", "corporate event", "corporate access", "conference
  presentation date", "investor relations event" returns NOTHING relevant — the mnemonics simply do
  not exist in the API field dictionary. What exists is shareholder-meeting scoped and snapshot-only:
  `LAST_CORP_MEETING_DT` / `LAST_CORP_MEETING_TYP` / `NEXT_CORP_MEETING_DT` / `NEXT_CORP_MEETING_TYP`.
  On NVDA these returned `2026-06-24 / "Annual Shareholder"` — the AGM, not an analyst day.
- **Those corp-meeting fields are snapshot-only**: `hist()` on them → `BAD_FLD: Not valid historical
  field`. So there is no way to walk back the event calendar to 2015. EVTS<GO> data is Terminal-GUI /
  Data-License territory, not DAPI.
- **No SEC filing list over DAPI.** `CO_FILINGS`, `LATEST_FILINGS`, `SEC_FILINGS` are all
  `BAD_FLD: Field not valid` via `bds()`. `COMPANY_FILINGS_AVAILABLE` → "Field not applicable to
  security" even for NVDA; `FILING_STATUS` → None. The one useful crumb is
  `CENTRAL_INDEX_KEY_NUMBER` (NVDA = `0001045810`), which is the join key to free SEC EDGAR
  full-text/submissions API — that is the correct source for 8-K item-2.02/7.01/8.01 work.
- **What DOES work cleanly** for event studies: `hist_batch` on `PX_LAST`,
  `TOT_RETURN_INDEX_GROSS_DVDS`, `DAY_TO_DAY_TOT_RETURN_GROSS_DVDS` — 75 daily rows,
  2014-12-12→2015-04-01, NVDA+AMD+INTC, **zero nulls**. Point-in-time `CUR_MKT_CAP` via `hist()`
  also works (NVDA Mar-2015 ≈ $12.3bn, in USD **millions**, vs the current-snapshot `CUR_MKT_CAP`
  which comes back in whole dollars — units differ between the historical and snapshot forms, do not
  mix them). `GICS_SECTOR_NAME`/`GICS_INDUSTRY_NAME` are current-snapshot only → survivorship/
  reclassification risk when matching peers historically.
- **`hist_batch` gotcha:** each returned point is keyed by the FIELD NAME, not `'value'` —
  `{'date': '2015-03-17', 'PX_LAST': '0.5813'}`. Parsing with `r.get('value')` silently yields an
  empty frame with the right column shape (looks like a Bloomberg failure; it isn't).

## 2026-07-26 — ASKB HTTP bridge: two new failure modes (AnalystDays)
- `schtasks /query /tn ASKB-HTTP /v` showing **`Last Result: 1`** = `run-http.cmd` fell back to
  `set PY=python`, the Windows Store alias, which will not execute from a scheduled task. Fix: launch
  the real interpreter `C:\Users\arjundivecha\AppData\Local\Python\pythoncore-3.14-64\python.exe`.
- **`ERROR: [Errno 11001] getaddrinfo failed`** in `askb_http.log` = a TRAILING SPACE on the
  `set ASKB_HOST=0.0.0.0` line (uvicorn tries to resolve `"0.0.0.0 "`). Writing the .cmd with
  chained `echo ...>>file` inside `prlctl exec cmd.exe /c` leaves trailing spaces on every line.
  Write guest .cmd files with `powershell Set-Content -Encoding ASCII @('line1','line2')` instead.
- **`{"error": "headless claude failed", "detail": "401 OAuth access token has expired"}`** — the
  ASKB MCP server shells out to headless `claude` inside the guest, which has its own OAuth session.
  Neither the Mac session nor the bridge can fix this: someone must run `claude` interactively in the
  Windows VM and re-authenticate. `askb_status` still reports `available: true` in this state, so
  status is NOT a sufficient health check for `askb_discover`.

## 2026-07-27 — CORRECTION to yesterday's entry: analyst/investor days ARE available, via BQL `company_events()` (AnalystDays)
The 2026-07-26 entry above concluded there is no analyst/investor-day event history on Bloomberg.
That is **WRONG for BQL** and right only for DAPI reference fields. ASKB supplied the missing route
and it validated over the live bridge. Corrected findings:
- **`company_events(dates=range(YYYY-MM-DD, YYYY-MM-DD))` works over `//blp/bqlsvc`** and returns one
  row per event with secondary columns: `FISCAL_PERIOD, MARKET_TIME, DATE, START_TIME, END_TIME,
  TYPE, DATE_STATUS, DESCRIPTION, ANNOUNCED_DATETIME, ADDRESS, ATTENDEES`. Verified: NVDA Investor
  Days on 2013-04-11, 2014-03-25, **2015-03-17**, 2016-04-05, 2017-05-10; AMD Analyst Day 2015-05-06.
  Event history goes back to at least 2012.
- **The `dates=range(...)` argument is REQUIRED for history.** Bare `company_events()` returns only
  the next upcoming event (one row).
- **`event_type='INVESTOR_DAY'` does NOT filter — it silently returns an empty result** (no error).
  Filter client-side. And do NOT filter on `TYPE`: historically A/I days are typed
  `SHAREHOLDER_MEETING` or `OTHER_SHAREHOLDER_MEETING`; the dedicated `INVESTOR_DAY` type only starts
  appearing in recent years. Match on the `EVENT`/`DESCRIPTION` text instead.
- **`ANNOUNCED_DATETIME` is NOT backfilled — this is the real wall.** Fill rate by event year across a
  6-name sample (NVDA/AMD/INTC/MSFT/WMT/TSLA, 1,572 events): 2012-2018 = **0%**, 2019 = 1.4%,
  2020 = 4.6%, 2021 = 0.8%, 2022 = 0%, 2023 = 10.3%, 2024 = 43.6%, 2025 = 87.2%, 2026 = 94.0%.
  Of 23 analyst/investor days found, only 4 carry an announcement date, all 2025-2026. So any
  strategy keyed on the ANNOUNCEMENT date is only backtestable from ~2024 forward on Bloomberg data.
  Event dates alone go back much further.
- **Large `company_events` payloads can fail to parse.** 7 of 30 ticker-window queries returned a
  `result = "..."` blob that a naive regex extractor could not recover (no Bloomberg error — the data
  is there). Keep windows to ~3 years and treat extraction failure as retryable, not as "no events".
- Still true from the 2026-07-26 entry: none of this is reachable through DAPI reference fields, and
  SEC filing lists (`CO_FILINGS`/`LATEST_FILINGS`/`SEC_FILINGS`) remain `BAD_FLD: Field not valid`.
- Working executor: `.../A Working/AnalystDays/scripts/pull_company_events.py`.

## 2026-07-27 — ASKB was typing into the BLOOMBERG COMMAND LINE, not ASKB (fixed) (AnalystDays)
Arjun reported prompts landing in the Terminal instead of the chat; confirmed on screen — the
Bloomberg command line held `SEAR i want to access bloomberg data programmatically, not` /
"No results found for your query", i.e. a previous ASKB question had been **executed as a Terminal
command**.
- **Cause:** `askb.ps1`'s `send` action called `Click-Rel` (which only moves the cursor and clicks —
  it never raises the window and never verifies) and then immediately `SendKeys ^v` + `{ENTER}`.
  When `Invoke-EnsureAskb` had just launched ASKB, the window rect was still settling, so the click
  missed and keyboard focus stayed on the Bloomberg command line that EnsureAskb had itself clicked
  to type `ASKB<GO>`. The ASKB window genuinely drifts — observed 208,208 -> 286,286 in one session.
- **Fix (applied):** new `Focus-Askb` helper re-reads the rect, raises the window, clicks, then
  requires `GetForegroundWindow() == ASKB handle` before any keystroke; retries 3x and **throws
  rather than typing blind**. A second foreground check sits immediately before the paste. Added
  `GetForegroundWindow` to the P/Invoke block. Verified: the full NVDA question landed in ASKB.
  Backup of the original: `askb.ps1.bak-20260727` (same directory).
- **Unrelated trap for screenshots:** the guest runs at **2x DPI** (virtual screen 3200x1333) while
  `Get-AskbWindow` reports *logical* coords, so `Shot` and `Scroll-Chat` both aim at the wrong
  physical pixels — captures come out cropped to the desktop and wheel events miss the chat pane.
  Multiply window coords by 2 when cropping a full-screen grab. NOT fixed in askb.ps1.

## 2026-07-27 — Bloomberg ANNOUNCED_DATETIME quality, and why EDGAR can't replace it (AnalystDays)
Follow-up to the company_events() correction above. Ground truth built from BQL
company_events() across the **S&P 500, 2023-2026: 21,819 events, 345 analyst/investor days,
237 with an announcement date** (`AnalystDays/scripts/build_ground_truth.py`).
- **ANNOUNCED_DATETIME is not just sparse, it is partly junk where present.** Of 237 labelled
  A/I days: 12.7% have a lead of exactly **0 days** (announcement stamped on the event date —
  no pre-event window, useless as a signal) and 5.5% are **negative** (announcement dated
  AFTER the event; e.g. FE 2025-03-10 event "announced" 2025-04-04). Only **77.2% have a
  usable lead >=7 days.** Quality improves sharply by year: usable share is 15% (2023),
  44% (2024), 85% (2025), 78% (2026). Always filter `LEAD_DAYS >= 7` before using these.
- Median usable lead is 26 days (mean 42, max 297) — consistent with the "long and variable
  lead time" the A/I-day literature describes.
- **SEC EDGAR full-text search is NOT a substitute for announcement dates.** Tested against the
  183 usable labels: **53% recall, only 19% of hits within +/-3 days, and 68% of hits LATER than
  the true announcement (median +19 days).** Cause: firms announce A/I days by press release,
  not by SEC filing. Walmart held Investor Days in 2025 yet has ZERO filings containing
  "investor day" in 2024-2026 (same CIK returns 101 hits for "dividend", so the query works;
  106 distinct companies did 8-K the phrase in Feb 2025, so the phrase index works). EDGAR hits
  are typically the event-day 8-K furnishing the slide deck. Endpoint used:
  `https://efts.sec.gov/LATEST/search-index?q=...&ciks=<10-digit>&startdt=&enddt=` (needs a
  declared User-Agent; covers 2001+).
- **Alpha Vantage NEWS_SENTIMENT returns news back to at least 2015**, deeper than its
  documented 2022 start — `time_from`/`time_to` really are honoured (verified: WMT Feb-2015
  returned 11 articles all dated 2015-02). Precision on A/I-day announcements is good (52%
  recall on n=23, matches same-day or +1). But the **free tier is 25 requests/DAY** (not per
  minute), and 2015 coverage is ~11 articles/month vs ~50 per 3-day window today. Fine for
  spot checks, unusable for a universe scan without a premium plan.
- FMP `v3/press-releases/{sym}` is now a **legacy endpoint** (dead for keys created after
  2025-08-31) and `stable/news/press-releases` is not in our plan.

## 2026-07-27 — Wall Street Horizon via IBKR: the analyst-day announcement source (AnalystDays)
Not Bloomberg, but recorded here because it is the complement to `company_events()` and the two
cross-validate. WSH corporate events reached through the **Interactive Brokers TWS API**
(`reqWshMetaData` / `reqWshEventData`) on an Enchilada Pro trial.
- **Live account only.** The paper-trading account returns `Error 10276: News feed is not
  allowed` and every request comes back EMPTY with no other clue. Working setup: TWS on port
  **7497**, `ib_async` 2.1.0. (Gateway paper 4002 = blocked.)
- **There is NO dedicated "Analyst Day" event type**, despite marketing copy claiming
  "analyst/capital markets days". The feed has 24 types; analyst days are a SUBTYPE of
  `wshe_ic` ("Investors Conference"), identified by `wshe_ic_type == "Analyst Day"`.
- **The payload field names differ from the metadata column labels — trust the payload.**
  Metadata advertises `presenter_announce_date`, `ic_type`, `event_status`; the actual JSON
  uses **`announce_date`, `wshe_ic_type`, `wshe_event_status`**. Parsing by the metadata names
  silently yields an all-None column (looks like an empty field; it isn't).
- **`announce_date` fill is 463/466 = 99.4%** across a 6-name sample 2018-2026 — compare
  Bloomberg's `ANNOUNCED_DATETIME` at 0% before 2023. Median lead 38 days, IQR 13-78, max 285,
  82% with lead >=7d. `organizer == "NONE"` marks a company-hosted event (broker-run
  conferences carry the bank's name) — the distinction the A/I-day literature requires.
- **History floor is 2018.** Requesting 2010-2019 year by year for NVDA/INTC/WMT returned
  **zero events of any type before 2018**; investor-conference records effectively start 2019.
  Bloomberg has NVDA Investor Days for 2013-2017 that WSH simply does not carry. So WSH = deep
  fields / shallow history; Bloomberg `company_events()` = shallow fields / history to 2012.
- **Cross-validation:** WSH and Bloomberg independently agree on AMD Analyst Day 2025-11-11
  announced 2025-08-11. Two unrelated vendors matching is decent evidence both are real.
- Requests are per-conId and sequential, so a universe-scale pull is thousands of round trips —
  check IBKR pacing limits before attempting an S&P 500 x 8-year extract.

## 2026-07-27 — Point-in-time Russell membership WORKS in BQL (survivorship-free universes) (AnalystDays)
Contradicts the assumption that PIT index membership is a dead end here — the MSCI wall in
`global-equities.md` does NOT apply to Russell.
- **`get(name()) for(members('RAY Index', dates=2019-06-30))` works** and, crucially, returns
  companies that have since delisted, as Bloomberg inactive IDs (e.g. `1812209D UW Equity`).
  Same for `SPX Index`. Verified across 2018-2026 June snapshots.
- Taking the **union of 9 annual Russell 3000 snapshots gives 5,120 unique securities vs 2,998
  in the current membership** — i.e. a current-members-only universe silently omits **41%** of
  the names that were ever in the index. That is the survivorship bias, quantified.
- **Trap: the `TICKER` field for inactive/secondary lines returns Bloomberg's internal code**
  (`9666627D`), not a real exchange ticker. Anything downstream that expects a tradeable symbol
  must test `str.isalpha()` first, or use `ID_ISIN` (5,118 of 5,120 populated).
- Cost note: membership queries are cheap, but resolving identifiers touches every unique
  security once and so bites the MONTHLY UNIQUE-SECURITIES cap — 5,120 names in this case.
  Cache the result (this project writes `universe/universe.parquet` and skips resolved names).

## 2026-07-27 — IBKR contract resolution by ISIN: exchange must be OMITTED (AnalystDays)
For mapping a Bloomberg universe onto IBKR conIds (needed for WSH event pulls):
- **`Contract(secType='STK', exchange='SMART', secIdType='ISIN', secId=...)` FAILS** with
  "No security definition has been found" even for securities IBKR definitely carries.
  **Omitting `exchange` entirely works**: `Contract(secType='STK', currency='USD',
  secIdType='ISIN', secId=...)`. This is the single highest-yield fix.
- Resolution rates measured on random samples of the Russell union: **current members 60/60 =
  100%; dropped/delisted 43/60 = 72%** (~88% of the 5,120-name universe overall). IBKR simply
  has no contract for ~28% of delisted names, so a residual survivorship gap remains on the
  IBKR side even with a survivorship-free Bloomberg universe — state it, don't hide it.
- Dropping `currency` as a further fallback resolves more names but returns **"Ambiguous
  contract"** matches on foreign lines (German XETRA/GETTEX in EUR). Try ISIN+USD FIRST so US
  lines win; only genuinely non-US-listed names fall through to the ambiguous branch.
- Throughput: WSH `reqWshEventData` is ~0.12s/request and one request covers a security's
  ENTIRE 2018-2026 history (`totalLimit>=1000`; NVDA returns 565 records and saturates). No
  pacing violations over rapid sequential calls. A 5,120-name universe pull runs at ~4-5
  securities/sec including contract qualification — roughly 20 minutes end to end.

## 2026-07-28 — Project rename: AnalystDays -> WSH
The analyst/investor-day strategy project referenced in the 2026-07-26/27 entries above now
lives at `/Users/arjundivecha/Dropbox/AAA Backup/A Working/WSH/` (was `.../A Working/AnalystDays/`).
All scripts, data, the `.venv-ib` env and the `com.arjun.wsh-snapshot` launchd job moved with it.

## 2026-08-06 — BQL PIT cash-flow fundamentals require actual-only + LR + explicit as-of (LifeCycle)
Live AAPL tests against `//blp/bqlsvc` corrected several plausible-looking ASKB suggestions.
- **As-of alone is not actual-only.** Before AAPL's FY2022 release,
  `cf_cash_from_oper(fpt=a,fpr=2022,as_of_date=2022-10-26)` returned a Bloomberg estimate.
  Add `fa_act_est_data=a`; then the pre-release result is null and the post-release result is
  the reported value. The defensible PIT combination is `fa_act_est_data=a, fs=lr,
  as_of_date=<date>`.
- For an as-of **range**, BQL emits observations on revision/event dates and nulls afterward.
  Add `fill=prev` to construct a carried-forward daily/monthly PIT panel.
- Fundamental items belong directly in `get(...)`; `.value` is invalid here. BQL returns
  `REVISION_DATE`, `PERIOD_END_DATE`, `AS_OF_DATE`, and `CURRENCY` as secondary columns.
- In `let(...)`, terminate the final assignment with `;`. `fpr=2022` worked for annual data;
  `fpr='2022FY'` did not. The full `as_of_date=` parameter worked; the `aod=` alias did not.
  `fs=lr`/`fa_filing_status=lr` worked; `fa_filing_status=OR` did not.
- `fpt=q` is discrete: AAPL 2025Q3 CFO was 27.867B, exactly 2025Q3 YTD 81.754B minus
  2025Q2 YTD 53.887B at the same explicit as-of date. Current/revised Q2 YTD was 55.741B,
  demonstrating why YTD subtraction without an as-of anchor is unsafe.
- `get(cf_cash_from_oper(...), cf_cash_from_inv_act(...), cf_cash_from_fnc_act(...))` with
  `fpo=range(-10,0), fpt=a, fa_act_est_data=a, fs=lr` returned 2015-2025 first-filed annual
  values and revision dates efficiently in one query. Validate restatement/sign-reversal and
  delisted cases before treating this as a complete vintage audit trail.
- `announce_dt(dates=2022-10-27)` returned null through this BQL route, so it was not validated;
  first-filed `REVISION_DATE` remains the tested Bloomberg-availability timestamp.

### 20-company adversarial cohort result
A follow-up live run covered 17 active large companies plus acquired/delisted TWTR, ATVI and
CERN, with 11 annual periods per field/status where available.
- All 20 identifiers resolved, including all three inactive names, and all **120/120**
  field-level tests were null one day before the LR revision date and equal to the LR reported
  value one day after it when using `fa_act_est_data=a, fs=lr, as_of_date=...`.
- LR versus MR produced **93 numeric changes across 654 field-periods**, but only **3 sign
  reversals** and 3 Dickinson stage changes: AIG FY2018 CFO, GE FY2021 CFO and JPM FY2017 CFI.
  Two of the three were financial firms, reinforcing the separate financial-sector boundary.
- **Do not use a single field's revision date as the stage availability date.** In 23 of 218
  classifiable firm-periods, CFO/CFI/CFF had different LR revision dates; the maximum gap was
  26 days. The PIT lifecycle label becomes available on `max(cfo_revision_date,
  cfi_revision_date, cff_revision_date)`.

## 2026-08-06 — Maximum-history PIT research-vintage extraction (Global Data Mart)
- Date range is free for historical requests: a security-field request costs the same whether
  it starts in 2010 or at the earliest available date. The frozen GDM price build therefore
  requests 1900-01-01 through 2026-06-30 and retains whatever Bloomberg returns.
- Deep BQL fiscal-offset requests work (`fpo=range(-100,0)` annual and `range(-400,0)`
  quarterly), but Bloomberg materializes null placeholder rows before actual coverage. Preserve
  them in the compressed raw response for audit, and remove rows with null VALUE from the
  canonical fact table. AAPL's first non-null annual observations were in the late 1980s and
  the quarterly query returned roughly 130 populated quarters.
- A `let` alias is not always the returned result key. `TOTAL_EQUITY` assigned to `#f10`
  returned as `RR007`; all other tested fields retained `#fNN`. Use an explicit result-key
  override in the field catalog and fail loudly on unknown result items.
- PIT controls for fundamentals do not transfer uniformly to static identity fields. In
  particular, `name(dates=...)` hidden behind a `let` alias failed to resolve, and
  `id_bb_security()` was not a valid BQL item. Pull identity/GICS fields through reference data
  when needed and mark them `metadata_is_point_in_time=false`; do not label them as frozen PIT.

## 2026-08-06 — A quota marker needs a terminal-wide circuit breaker, not only an exception
- The GDM research-vintage build correctly stopped on a BQL payload marker, but its original
  implementation raised before preserving the rejected payload. That made the exact Bloomberg
  marker unrecoverable and left other projects free to continue calling the same terminal.
- OpusBloomberg now owns the shared guard in `quota_guard.py`. A match persists the exact
  response and context under `outputs/quota_incidents/`, atomically creates
  `outputs/BLOOMBERG_HARD_STOP.json`, raises a non-retryable error, and sends a best-effort
  macOS notification. Every `BBG` connection/request checks the sentinel immediately before
  sending; direct BQL code must do the same explicitly.
- Bloomberg exposes no dependable remaining-BQL-compute counter. The marker is a refusal, not
  advance notice. Preflight hit arithmetic remains necessary but cannot replace the hard stop.
- `ping()` must re-raise `BloombergQuotaError`; converting it to `False` disguises a quota
  breach as a routine connection failure.

## 2026-08-08 — The field catalog was NOT a census: FieldListRequest finds 73,159 fields, 16,094 more than we had (OpusBloomberg)
Run: `research/bloomberg_field_audit.py` (metadata-only, ZERO data-quota cost, ~3 min total).
Run dir: `OpusBloomberg/outputs/discovery/field_audit_20260808_112527/`

Finding 1 — **`FieldListRequest` IS entitled on this DAPI seat** (an open question in the
2026-08-08 deep-research report). `fieldType="All"` is accepted; one request returned the full
list in 92 s across ~735 partial-response messages. No search term involved.

Finding 2 — **The 2026-06-12 catalog covers only 78.0% of the field universe.** Census 73,159
unique fields vs 57,126 in `bloomberg_field_catalog.parquet` → **16,094 missing**. The
union-of-88-searchSpecs pattern (lessons 2026-06-12 Finding 3) converges on the *lexicon*, not
the catalog. That earlier "~80 broad+narrow specs converge on the full catalog" conclusion is
**wrong** and is corrected here.

Finding 3 — **What was missed is not random: 49% of the gap is ARD/ARDR — As Reported Data.**
ARD 5,587 + ARDR 2,251 = 7,838 fields of as-reported (unrestated) financial-statement line
items. This matters: as-reported fundamentals are what you want for point-in-time backtests to
avoid restatement bias, and we did not know they were addressable. Other missed families:
AAR 365, CUSTOM 341, SHARED 324, IS_ 554, BS_ 339, CF_ 92, `_RT` realtime variants 505,
insurance/regulatory (AMBEST 192, AHA 217, OSFI 136), central banks (FED 153, SARB 72),
industry (OIL 147, MINING 77, NGL 63), MSCI 158, CDP 68. The 88 specs were generic English
words; "ARD Cumulative Effect of Accounting Change - Net" matches none of them.

Finding 4 — ⚠️ **`categoryName` is an ARRAY element in FieldInfoRequest responses and is
usually EMPTY.** `hasElement("categoryName")` returns True while `numValues()` is 0, so
`getElementAsString()` raises `IndexOutOfRangeException(..., 327691)`. This killed all 161
chunks of the first audit run. Always read apiflds fieldInfo elements array-aware and
empty-safe (`el.isArray()` → join values, else `getValueAsString()`, wrapped in try). Practical
consequence: **FieldInfoRequest cannot supply categories** — only
`CategorizedFieldSearchRequest` can, so the 16,094 backfilled rows have mnemonic, description,
datatype and overrides but an EMPTY `category`. 14,095 of them (87.6%) do carry override lists.

Finding 5 — 61 fields are in the old catalog but absent from the FieldList census, so
`FieldListRequest` is not a strict superset of CategorizedFieldSearch either. Small, unexplained,
worth a look before treating 73,159 as final.

Finding 6 — `quota_guard._normalize_service()` only knows `bql` and `refdata` and raises
`ValueError: Unknown Bloomberg service: //blp/apiflds`. Metadata services have no scope of their
own. Map apiflds → `"refdata"` (Arjun's call, 2026-08-08): blocked by terminal-wide and refdata
stops, allowed under a BQL-compute-only stop — matching quota_guard's own `refdata_allowed: true`.

Finding 7 — Chunking `FieldInfoRequest` at 100 IDs/request worked for all 161 chunks, ~0.4 s
each. The per-request cap is still unknown but is at least 100.

## 2026-08-09 — BDS at scale: three gotchas that zeroed event pulls (Global Data Mart)
- **Empty scalar sub-elements raise.** `getValueAsString()` on an empty scalar (e.g. a blank
  'Payable Date' in DVD_HIST_ALL) raises IndexOutOfRangeException — the same behavior the
  2026-08-08 field audit hit on categoryName. `bbg.py` bds/bds_batch now route through
  `_safe_scalar_str()` (None for empty). Fix in OpusBloomberg commit of 2026-08-09.
- **bds_batch raised per-security field errors for the whole batch.** In a survivorship-
  corrected universe every ~100-name batch contains a delisted shell for which an event field
  is "BAD_FLD: not applicable", so strict batching zeroes entire pulls while looking like
  clean empty results. `bds_batch(..., lenient=True)` now maps per-security field errors to
  empty lists; default stays strict.
- **Zero-event BDS results must be verified, not trusted.** One run returned all-empty
  buybacks in-session while the identical fresh-session call returned 95k events (root cause
  unproven; suspected drain/session state on the 3rd large family in one session). Rule:
  after any BDS pull, assert total events > 0 per family before writing caches — empty batch
  caches otherwise mask the failure on every later run. Prefer one family per session.
- Field-set-keyed batch caches: cache files keyed only by chunk/batch index silently
  satisfied a different field list's run (7-field stage skipped by a 46-field run's cache).
  Key resumable caches by a hash of the field set.

## 2026-08-09 — BBG gains bdib() and entitlements(); DAPI has no usable entitlement layer (OpusBloomberg)
Prompted by evaluating xbbg-mcp. Verdict on that server: **don't adopt it** — it has no
knowledge of `quota_guard`, so it hands an agent an unguarded path to bdp/bdh over arbitrary
security lists, which is the exact shape of the 2026-07-27 breach. Its `bflds` tool is also now
strictly worse than the local 73,220-field catalog. Only two of its tools named real gaps in
`bbg.py`, and both were cheaper to add directly.

Finding 1 — **`BBG.bdib()` added** — IntradayBarRequest over `//blp/refdata`, inside the existing
quota guard and `_drain()` pump. Verified live: AAPL 2026-08-07, 60-min bars → 7 bars, correct
session window, closing-auction volume spike (10.5M vs ~2M) on the final bar.
Two traps it now documents and validates:
- ⚠️ **`startDateTime`/`endDateTime` are UTC**, not exchange-local and not Pacific. A US cash
  session is ~13:30–20:00 UTC in summer. Local times silently return the wrong window or nothing.
- ⚠️ **Intraday retention is far shallower than daily history.** An empty result for an old date
  is retention, not a bug. And unlike `hist` (1 hit per security×field regardless of range), an
  intraday sweep across many securities/windows is expensive — budget it like a ref-loop.

Finding 2 — ⚠️ **There is no usable entitlement layer on a DAPI seat.** `session.createIdentity()`
returns an identity that reports `seat_type = INVALID_SEAT` and fails EVERY EID check
(`hasEntitlements` → False) **while data requests in the same session succeed normally** (AAPL
priced at 313.33 during the exact test). Desktop API has no authorization step — entitlements
ride on the logged-in Terminal user. `BBG.entitlements()` therefore returns `applies: False` with
an explanatory note rather than a misleading `entitled: False`; a bare False there would read as
"data unavailable" and be wrong. **The authoritative availability test is still a 1-security
`ref()` call.** This also partly answers the deep-research report's unanswered SAPI-vs-BPIPE
question: the EID machinery exists in blpapi but is inert on this connection type.

Finding 3 — Bridge-topology correction for anyone reasoning about MCP servers or wrappers: the
blpapi CLIENT runs on macOS and connects over TCP to the VM's DAPI port (10.211.55.3:8194).
Nothing needs to run on the Windows side except the Terminal itself.
