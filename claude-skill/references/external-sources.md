# External Knowledge Sources — Curated & Archived

Deep web search 2026-06-11. Machine-readable artifacts are archived locally in
`references/external/` (licenses: Apache-2.0, CC0, or Bloomberg-published reference docs).
Re-fetch from the URLs below if they go stale.

## Archived locally in `external/`

| File | Source | What it contains |
|---|---|---|
| `openfigi_exchange_codes.csv` | [OpenFIGI](https://www.openfigi.com/api/documentation) (Bloomberg-published) | **The authoritative exchange-code table**: every Bloomberg exchange suffix (UN/UW/UQ/LN/JT…) → exchange name, composite code, ISO country. Settles "which suffix is which venue" permanently. |
| `xbbg_exchanges.toml` | [xbbg](https://github.com/alpha-xone/xbbg) `defs/exchanges.toml` (Apache-2.0) | Exchange sessions keyed by ISO MIC: trading hours, pre/post-market minutes, Asian lunch breaks, BBG-exchange-code→MIC fallback, country→IANA-timezone table. Essential for intraday work. |
| `xbbg_exch.yml` + `xbbg_assets.yml` | xbbg v0.7.7 (Apache-2.0) | Per-exchange `allday`/`day` session windows + the asset-class → exchange-key lookup that turns a Bloomberg ticker into a timezone/session. |
| `findatapy_all_econ_tickers.csv` | [findatapy](https://github.com/cuemacro/findatapy) conf/ (Apache-2.0) | ~1,200 economic indicators mapped to FRED/Quandl/**Bloomberg** tickers (479 Bloomberg Index tickers): global CPI/PMI/unemployment/GDP + all US states. Cross-check/extend our 34-country map. |
| `findatapy_time_series_fields_list.csv` | findatapy (Apache-2.0) | Generic→mnemonic field map. Notable: the ECO survey family — `ACTUAL_RELEASE`, `BN_SURVEY_MEDIAN/AVERAGE/HIGH/LOW`, `BN_SURVEY_NUMBER_OBSERVATIONS`, `ECO_RELEASE_DT`, `FIRST_REVISION`, plus futures fields `FUT_CUR_GEN_TICKER`, `FUT_NOTICE_FIRST`, `LAST_TRADEABLE_DT`, `OPEN_INT`. |
| `findatapy_fx_vol_tickers.csv` | findatapy (Apache-2.0) | Full FX vol-surface ticker grid: ATM (`EURUSDV1M`), 25D risk reversals (`...25R1M`), butterflies (`...25B1M`) across ~14 pairs × ON–5Y tenors, with `CMPN Curncy` vendor form. Complements ASADO's 24-pair verified set. |
| `findatapy_fx_forwards_tickers.csv` | findatapy (Apache-2.0) | FX forward/NDF ticker grid (`EURON CMPN Curncy` style) across pairs × tenors. |
| `bql_data_items.parquet` | [sbctreasury/bloomberg-mcp](https://github.com/sbctreasury/bloomberg-mcp) (MIT) | **The 2,500 most-used BQL data items** ranked by usage weight (columns: code, description, weight). Offline BQL field lookup: `pd.read_parquet(...)` then filter description. Top entries: id(), px_last(), name(), cur_mkt_cap(), crncy(), yield_(), maturity(), pe_ratio(). |
| `bloomberg_field_catalog.parquet` | **Harvested in-house from //blp/apiflds, 2026-06-12; audited and extended 2026-08-08** (`research/bloomberg_harvest.py` + `research/bloomberg_field_audit.py`) | **THE field catalog: 73,220 unique fields** (243,740 field×category records, 2,034 categories) with mnemonic, description, datatype, AND per-field override ID lists (191k records carry overrides). The 2026-08-08 FieldListRequest audit added 16,094 fields the original 88-searchSpec sweep missed — half of them ARD/ARDR as-reported fundamentals; those rows have an empty `category` (see fields.md). This is the in-house equivalent of Bloomberg's auth-gated Enterprise Data Catalog — **check here FIRST before any FieldSearchRequest**: `pd.read_parquet(...)` then filter `description`/`mnemonic`. Quota-free to rebuild/refresh. |
| `bloomberg_curves_catalog.csv` | Harvested in-house from //blp/instruments curveListRequest, 2026-06-12 | **1,555 curve tickers across 74 countries**: ticker, description, country, currency, curveid (e.g. I25), type, subtype. Covers sovereign actives (YCGT*), BVAL (BVIS*/BVSC*), swap (YCSW*), muni, credit, inflation curves. Feed any ticker to BQL `curveMembers()`. |
| `pdf/ice-futures-on-bloomberg.pdf` | [ICE](https://www.ice.com/publicdocs/data/ICE_on_Bloomberg.pdf) | ICE energy futures Bloomberg tickers + the standard futures month-code scheme (COF7 = Jan-2007 Brent), spread ticker forms (COQ7COU7). |
| `pdf/bql-factsheet-general.pdf` | Bloomberg (via Mao GitBook mirror) | The general BQL FactSheet — completes the set alongside the fundamentals + fixed-income factsheets. |
| `bql-gitbook/` | [Michael Mao GitBook](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql) | Offline archive of the best free BQL narrative (get/for/let, filter, aggregates, AOD). The live site also answers natural-language questions: `GET <page>.md?ask=<question>`. |
| `pdf/blpapi-developers-guide-2.54.pdf` | [Bloomberg](https://data.bloomberglp.com/professional/sites/4/blpapi-developers-guide-2.54.pdf) | **The schema bible.** 2014 but the only public doc with Appendix A (full request/response element schemas for //blp/refdata, //blp/apiflds, mktdata, authorization) and Appendix B (error codes per request type). The 2016 Core guide LACKS these appendices. |
| `pdf/blpapi-core-user-guide.pdf` | Bloomberg | Companion conceptual guide (events, requests vs subscriptions). |
| `pdf/blpapi-core-developer-guide.pdf` | [Bloomberg](https://data.bloomberglp.com/professional/sites/10/2017/03/BLPAPI-Core-Developer-Guide.pdf) (v1.6, 2016) | The Core **Developer** Guide — newer than 2.54 for request walk-throughs: §13 intraday bar/tick request+response handling, §15.7 BEQS request. Complements 2.54 (which has the schema appendices this one lacks). |
| `pdf/bql-fundamentals-factsheet.pdf` | Bloomberg (WU Vienna mirror) | Official BQL fundamentals reference: `FA_PERIOD_TYPE` (A/Q/S/LTM), `FA_PERIOD_OFFSET`, `AS_OF_DATE`/`AOD` point-in-time, `EST_SOURCE`, BDP/BDH→BQL migration table. |
| `pdf/bql-fixed-income-factsheet.pdf` | Bloomberg (WU Vienna mirror) | BQL fixed-income universe/fields companion. |
| `pdf/bloomberg-excel-desktop-guide.pdf` | Bloomberg (WU Vienna mirror) | Excel add-in BDP/BDH/BDS formula reference — maps 1:1 onto our ref/hist/bds methods. |

## High-value online sources (not archived — link out)

### Official
- [bloomberg.github.io/blpapi-docs](https://bloomberg.github.io/blpapi-docs/) — current SDK 3.26.x class/method reference (C++/Java/.NET/Python). The up-to-date API surface the PDFs lack.
- [blpapi-http API guide](https://github.com/bloomberg/blpapi-http/blob/develop/doc/http-api-guide.md) — official Bloomberg repo showing exact JSON shapes of refdata requests/responses. Best machine-readable schema reference.
- [msitt/blpapi-python examples](https://github.com/msitt/blpapi-python/tree/master/examples/demoapps) — canonical patterns for `ApiFieldsExample.py` (//blp/apiflds) and `SecurityLookupExample.py` (//blp/instruments) — the two services BBG doesn't wrap yet. `snippets/apiflds/FieldSearchRequests.py` shows the two request-shaping levers worth reusing on any re-harvest: `exclude.fieldType = "Static"` and `returnFieldDocumentation = False`. The four apiflds request types (Categorized/FieldInfo/FieldList/FieldSearch) have been byte-identical from the 2012 examples through the current ~3.26.x SDK — safe to build on.
- **blpapi wheels come from Bloomberg's own public pip index** — no Professional Services request needed:
  `pip install blpapi --index-url https://blpapi.bloomberg.com/repository/releases/python/simple/`
  (confirmed 2026-08-08). The C++ SDK/runtime is still a separate download and is never redistributed by third-party packages — every wrapper expects you to supply it (`BLPAPI_ROOT`/`BLPAPI_LIB_DIR`).
- [OpenFIGI API](https://www.openfigi.com/api) — **free, uncapped** ISIN/CUSIP/SEDOL/ticker→FIGI/ticker mapping (250 req/min with free key, 100 jobs/req). See "quota-free resolution" lesson below.

### Community (priority order)
- [BBGsymbols R package](https://bautheac.github.io/BBGsymbols/) (CC0) — futures tickers with FIGIs + contract specs, futures month codes (F=Jan…Z=Dec), roll-type symbols, CFTC position tickers. `.rda` format — extract with `pyreadr` if needed.
- [Numerai forum: Understanding Bloomberg Tickers](https://forum.numer.ai/t/understanding-bloomberg-tickers/1905) — composite vs exchange-code edge cases (Istanbul has no composite; BRK/A share-class slashes; Canada `/`→`-`).
- [pdblp issue #56](https://github.com/matthewgilbert/pdblp/issues/56) — the canonical unadjusted-price recipe (`CshAdjNormal/CshAdjAbnormal/CapChg = False`; AAPL 2014-06-09: $647 raw vs $20 adjusted).
- [Mengjie Xu: Bloomberg API notes](https://mengjiexu.com/post/bloomberg-api/) — the random-column-ordering gotcha on multi-field requests + mass-download patterns.
- [Yiyang Zhang: Bloomberg recipes](https://yiyangclarkzhang0201.com/code-and-data/bloomberg/) — adjustment overrides with real numbers; option IVOL override combos (`IVOL_DELTA_LEVEL`, `IVOL_MATURITY`).
- [WSO: Bloomberg API limits thread](https://www.wallstreetoasis.com/forum/asset-management/bloomberg-terminal-api-limit) — corroborates our limits.md (500k/day, monthly unique-securities cap, BQL has higher limits, Bloomberg often resets accidental breaches on request).
- [Penn LibGuide: API/Excel](https://guides.library.upenn.edu/bloomberg/excel) — clearest statement of download limits + the "data may not leave the local machine" portability rule.
- [HKUST LibGuide: Formulas](https://libguides.hkust.edu.hk/bloomberg/formulas) — override method, `PER=`/`CURR=` args, download templates.
- [Cornell cheat-sheet PDFs](https://guides.library.cornell.edu/bloomberg_intro/CheatSheets) — per-asset-class terminal cheat sheets (CDS, FX, Fixed Income, Economics).
- [liminfo Bloomberg reference](https://www.liminfo.com/reference/bloombergref) — searchable terminal-function + Excel-formula catalog.
- [Michael Mao GitBook: BQL](https://michael-mao.gitbook.io/bloomberg/bql/bloomberg-query-language-bql) — best free BQL narrative (get/for/let, filter, aggregates, AOD).

- [ArturSepp/BloombergFetch](https://github.com/ArturSepp/BloombergFetch) (MIT) — compact (~400-line)
  quant-workflow shim: dividend histories, implied-vol surfaces, active futures-curve construction,
  with corporate-action adjustment handling baked in. Copy patterns, not the dependency.
- [kieranjwood/deepm](https://github.com/kieranjwood/deepm) — validated 50-asset macro ticker map
  (short code → Bloomberg ticker across equities/rates/commodities, e.g. FB→FB1 Comdty US 5Y note)
  + transaction-cost matrices in CSV. Useful cross-check for futures universes.
- [MarekOzana/polars-bloomberg](https://github.com/MarekOzana/polars-bloomberg) (Apache-2.0) — the most
  modern wrapper (2024-25, actively maintained): clean `bql()` response parsing into typed DataFrames,
  `bdib()` intraday bars, and the **only documented `bsrch()` implementation** (//blp/exrsvc
  ExcelGetGridRequest for SRCH/BI domains). Copy its request shapes when extending BBG.
- [matthewgilbert/blp](https://github.com/matthewgilbert/blp) (successor to pdblp) — reference
  `beqs()` implementation (BeqsRequest, PRIVATE/GLOBAL, PiTDate override) and a services map
  showing which request type goes to which service.
- [sbctreasury/bloomberg-mcp](https://github.com/sbctreasury/bloomberg-mcp) (MIT) — **17 BQL reference
  files + 27 verified test queries** (equity, FI, credit, CDS, returns, curves, funds, securitized,
  functions). Contains verified parameter names (`yield_type`, `duration_type`, `spread_type`) that
  Bloomberg doesn't document well. Content **integrated into `references/bql-extended.md`** (2026-06-12).
  Also includes `data/bql_data_items.parquet` with the 2,500 most-used BQL data items ranked by usage.

### Not worth incorporating (checked and rejected)
- blp/pdblp/OpenBB/gs-quant internals — wrappers with no embedded ticker/field dictionaries
- Bloomberg marketing fact sheets (Fundamentals/Classification/ESG) — coverage prose, no mnemonics
- `data.bloomberg.com/fields/` (40k-field Enterprise Data Catalog) — auth-gated, not publicly accessible
- Data License `fields.csv` — real but subscriber-only
- bemu API emulator — author disclaims wire-format fidelity; use blpapi-http guide instead
- Generic university LibGuides (Yale/BU/Duke) — BDP/BDH basics we already have

## Known gaps no public source fills
- `help.bquant.blpprofessional.com/bql/data-items/{CODE}` (official per-field BQL docs) is
  **auth-gated behind Bloomberg SSO** (302 → bsso.blpprofessional.com) — verified 2026-06-12.
  Use `external/bql_data_items.parquet` + FLDS<GO> instead.
- No public doc on ECO ticker *construction* syntax (terminal-only via ECST<GO>) — our
  proven-tickers.md country maps are better than anything public. Treat as a moat.
- No newer public schema appendix than the 2014 v2.54 guide — current schemas only via the
  SDK's runtime `service.getSchema()`.
- Bloomberg launched a paid **Point-in-Time data product** (Apr 2024) for as-reported
  fundamentals with earnings timestamps — relevant if PIT backtests ever justify the cost.
