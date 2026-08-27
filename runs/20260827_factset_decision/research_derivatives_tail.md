# FactSet derivatives & credit tail (deep-researcher agent, 2026-08-27)

Method: search degraded; agent instead used FactSet's FULL PUBLIC SITEMAP (975 URLs, **407
marketplace product pages** = complete public feed/API catalog) + a clone of factset/enterprise-sdk
(**163 OpenAPI specs**). Near-exhaustive for API/FEED products; NOT exhaustive for Workstation-only
content (Data Navigator / OA are auth-gated). "Absent from public catalog" ≠ "absent from FactSet".

## 1. SOVEREIGN & CORPORATE CDS — ❌ NOT AVAILABLE as a market time series (high conf)
- VERIFIED NEGATIVE: no CDS dataset among 407 marketplace products; no CDS spread endpoint in any
  of 163 specs. CDS appears ONLY as an instrument type you supply — SecurityModeling.v4 enumerates
  CDS and CDSW as modellable types. That is a VALUATION ENGINE, not a spread feed. FactSet's own
  "CDS and CDX Option at FactSet" white paper is entirely pricing methodology.
- S&P Global (ex-IHS Markit) relationship IS live on FactSet but scoped to **evaluated BOND pricing,
  not CDS**: /markit-bond-prices-and-analytics/v1/ has 8 endpoints (prices, spread, yield,
  issuer-yield-curve, sensitivity, meta, abs-details, coupon) — none CDS.
- Negative signal: FactSet's own "Sovereign Credit Risk" research piece contains ZERO CDS references.
- ⚠️ Workstation CDS screen: unknown after search.
→ 2005+ 5Y/1Y sovereign CDS is NOT replaceable from FactSet. Separate vendor (S&P Global MI, ICE).
→ NOTE: **Datastream DOES carry sovereign CDS** (127 sovereign series) — Datastream beats FactSet here.

## 2. FX — vol surfaces ❌, forwards ✅
- **VOL SURFACES: VERIFIED NEGATIVE.** No OTC FX vol product in catalog; no FX implied-vol endpoint
  in any spec. Implied vol exists ONLY for LISTED options (FactSetOptions.v1 / RealTimeOptions.v4),
  and "Currently only OPRA exchanges ('-USA') and related underlying securities are supported."
  No ATM vol, no 25-delta RR/BF, for any currency pair.
  - Fenics Market Data (BGC) redistribution deal exists but began **2023**, is real-time/tick, and
    FactSet Tick History spans only "13+ years" → **no daily 2006+ FX vol surface even best-case.**
    MIGRATION-BLOCKING.
- **FORWARDS: VERIFIED POSITIVE.** Foreign Exchange Rate API (ForeignExchangeRate.v1): spots +
  forwards, **80+ currencies**, source **WM/Reuters** (LSEG passthrough, likely separately licensed).
  11 forwardPeriods: O/N, T/N, 1W, 1M, 2M, 3M, 6M, 9M, 1Y, 2Y, 5Y; bid/offer/mid; daily/weekly/
  monthly; historical ranges. WM began closing spot 1994 → 2006+ depth very likely.
- **NDFs: unknown.** Spec never says "NDF" and doesn't enumerate currencies. FX Composite Data
  (FactSet proprietary) DOES cover "FX Forward Curves (including NDFs)" but is **real-time
  streaming, not daily history.**

## 3. CREDIT INDEX OAS — ❌ NOT AVAILABLE at index level (high conf on the negative)
- VERIFIED at FIELD level: FactSet Benchmarks API is the only index API. Endpoints: constituents,
  fixed-income-constituents, index-snapshot, index-history, index-returns, ratios. Response fields:
  price, totalReturnLevel, totalReturnPercent(/QTD/YTD), priceReturnPercent, marketValue,
  adjMarketValue, weightClose, amountOutstanding, hedgeType, currency, dates.
  **There is NO OAS, spread, or duration field anywhere.** The `ratios` metric enum is equity
  fundamentals. LF98OAS/LUACOAS equivalents NOT retrievable.
- ⚠️ CRITICAL LICENSING POINT: FactSet carries "700,000+ indices from 150+ vendors including MSCI,
  S&P, FTSE Russell, Bloomberg, and ICE" but framed as DATA MANAGEMENT ("save time managing
  multiple data provider relationships") → **the CLIENT holds the ICE licence; FactSet delivers.
  FactSet is NOT a route around an ICE redistribution restriction.**
- What FactSet DOES have: **security-level** OAS in three places — S&P/Markit /spread ("Z Spread and
  OAS"), Fixed Income Analytics SDF ("30+ derived analytics, history back to **2010**"), and
  QuantFactorLibrary (OAS as a factor). Could rebuild index OAS bottom-up from
  fixed-income-constituents + security OAS — but that's a DIFFERENT series from the published index,
  and 2010 << 1990/1994.
- CDX/iTraxx on-the-run: absent from catalog and all specs.

## 4. FUTURES — ⬜ content exists, continuous series UNRESOLVED (med-high conf)
- VERIFIED NEGATIVE: **no historical futures price API in the entire 163-spec SDK.** FactSet Global
  Prices is equities-only (194k companies, 1.1M listings, 187 exchanges, daily back to 2006); all 18
  "futur" matches in its spec are the phrase "future dates".
- Underlying content IS there: Exchange DataFeed Solutions (350+ exchanges; asset types include
  futures, commodities, FX); Tick History (300+ venues, 18M+ instruments, 13+ years); Pricing &
  Reference Data claims "40+ years of instrument coverage" (marketing, unverified for futures).
- **ROLL CONVENTIONS: unknown / likely absent.** Only public trace is Real-Time Futures API
  (a Digital Portals reference/screener product) filtering chains by "whether to include rolling
  futures" — with NO roll-rule documentation. Grep of all 163 specs for
  `rollingFuture|continuous futur|roll convention|frontMonth` → **ZERO hits.**
  **Do not assume Bloomberg-style selectable rolls exist.**
  → NOTE: **Datastream documents SIX selectable roll rules** — Datastream beats FactSet here too.
- 12-deep contract months: plausible via exchange-datafeed symbology, unverified for daily history.

## BOTTOM LINE
Two hard blockers (sovereign CDS, FX vol surfaces), one blocked at index level (credit OAS —
security-level only, from 2010). Only FX forwards transfers cleanly. Futures has raw content but no
documented continuous-series construction.

Put to FactSet sales in writing: (a) any Workstation/Data Navigator CDS spread history + source;
(b) whether ICE BofA index OAS is deliverable through FactSet today and under whose licence;
(c) continuous-futures roll methodology and whether it is user-selectable.
