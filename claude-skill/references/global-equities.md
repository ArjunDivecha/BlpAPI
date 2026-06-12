# Global Equities — All-Countries / All-Stocks Machinery

Built and live-verified 2026-06-12 over the OpusBloomberg DAPI bridge. For work whose universe
is "every stock everywhere," not a fixed ticker list. Everything below was confirmed with real
pulls; quota costs noted.

## Universe sizing (verified)

`equitiesUniv(['active','primary'])` = **99,102 active primary equities across 169 countries**
(2026-06-12). Top: US 16,300 · CN 9,334 · IN 6,758 · CA 5,291 · BR 4,809 · KR 4,792 · JP 4,635.
Full per-country table: `external/equities_by_country.csv`.

```bql
get(count(group(id, country_iso()))) for(equitiesUniv(['active','primary'])) with(mode=cached)
```
- Counting/aggregating a 99k universe is ONE cheap BQL query when wrapped in `group()` —
  never enumerate-then-count client-side.
- Variants: add `filter(..., cur_mkt_cap(currency=usd)>1B)` before counting; swap
  `country_iso()` for `gics_sector_name()`, `exch_code()`, etc.

## Point-in-time index membership (verified — with a licensing wall)

| Index family | BQL `members(idx, dates=D)` | refdata `INDX_MEMBERS` |
|---|---|---|
| S&P (SPX) | ✅ 503 today / 502 @2015-06-30 | ✅ |
| Russell (RIY/RAY) | ✅ (RAY = 2,899 members via group()) | ✅ |
| FTSE (UKX) | ✅ 100 | (untested) |
| STOXX (SX5E) | ✅ 50 | (untested) |
| Nikkei / TOPIX (NKY/TPX) | ✅ 225 / 1,639 | (untested) |
| **MSCI (MXWD/MXEF)** | ❌ "No data available" (BENIGN exc.) | ❌ 0 rows, silent |

**The membership wall is MSCI-specific** — every other major family tested works; MSCI fails
on both routes, current AND historical. For global PIT universes without an MSCI license:
TOPIX-style broad local indices per country, Russell/S&P families, or `equitiesUniv` + your
own filters.

## Listing mechanics (all verified live)

| Need | Field(s) | Verified example |
|---|---|---|
| Primary exchange as MIC | `ID_MIC_PRIM_EXCH` | BRK/A US → XNYS; GARAN TI → XIST |
| Composite code of any listing | `COMPOSITE_EXCH_CODE` | VOD LN → LN; GARAN TI → TI |
| Listing → primary security | `EQY_PRIM_SECURITY_TICKER` + `EQY_PRIM_SECURITY_COMP_EXCH` | 7203 JP → 7203 / JP |
| ADR → local share | `ADR_UNDL_TICKER`, `ADR_SH_PER_ADR` | TSM US → 2330 TT, 5:1 |

- Share-class slashes work as-is over the API (`BRK/A US Equity` resolves; no escaping).
- Numeric tickers (Japan/Korea/HK…) need no special handling.
- Exchange-suffix master table: `external/openfigi_exchange_codes.csv`; session hours/timezones:
  `external/xbbg_exchanges.toml`.
- Bulk identifier resolution (ISIN/CUSIP/SEDOL → ticker): use OpenFIGI FIRST (free, uncapped,
  Bloomberg-owned) — see external-sources.md — then verify survivors with one ref_batch.

## Fundamentals coverage by country (verified 2026-06-12; full table: `external/fundamentals_coverage_by_country.csv`)

Of the 99,102 active primary "equities": **55.4% have revenue data, 33.0% have a PE.**
The gap is loss-makers; the rest of the shortfall is universe pollution — much of what carries
the Equity yellow key is not an operating company:

```
          n      rev%   PE%        n      rev%   PE%
US     16,300   36.8   17.9    JP    4,635   87.7   73.9
CN      9,334   74.4   49.9    TW    2,812   81.5   57.3
IN      6,758   85.5   61.6    HK    1,870   84.0   39.1
CA      5,291   53.2   11.1    VN    1,571   98.1   81.0
BR      4,809    7.6    4.4    IE    2,625    2.9    1.6
KR      4,792   57.7   35.1    LU    2,297    2.2    1.1
```
Interpretation (matters for any all-stocks screen):
- **Ireland/Luxembourg ≈ fund domiciles** — their "equities" are overwhelmingly funds/SPVs.
- **Brazil's 4,809 includes thousands of BDRs** (depositary receipts of foreign stocks).
- **US pollution = OTC shells/SPACs/trusts** — only ~6k of 16.3k US listings have revenue.
- Asia ex-China is the cleanest: VN/JP/HK/TW/IN universes are mostly real operating companies.
- Practical rule: filter `dropna(sales_rev_turn())` (or a security-type filter) into any
  `equitiesUniv` screen BEFORE counting or pulling, or your "universe" is ~45% noise.

## Per-stock foreign-investor flow (exchange-disclosed; partial coverage)

`FOREIGN_INV_NET_AMOUNT` / `FOREIGN_INV_TOTAL_BUYS` / `FOREIGN_INV_TOTAL_SELLS`:
✅ Taiwan stocks (2330 TT verified) · ❌ Korea stocks · ❌ indices. Test per market before use.

## Quota math for all-stocks work (do this BEFORE pulling)

- Hits = securities × fields per request; FIRST pull of a security in a month burns the
  monthly unique-security cap — 99k universe ≈ 20% of a 500k day for ONE field, and a huge
  monthly-cap bite. **Screen server-side first** (BQL filter/group → only survivors get pulled).
- HistoricalDataRequest: 1 hit per (security, field) regardless of date length — pull FULL
  history when touching a new name; never re-pull increments.
- Batch ≤ ~100–500 securities per ReferenceDataRequest; chunk hist at ~100 with 60s timeouts.
- A breach can lock data export for every user on the terminal for the month (limits.md).

## Backtest-safety checklist for global universes

1. PIT membership (above) — never current members for history (survivorship).
2. Per-ticker fiscal alignment (AAPL=Sep, MSFT=Jun) — forward-fill per ticker (fields.md).
3. `TOT_RETURN_INDEX_GROSS_DVDS` with `currency=USD` override for cross-country returns;
   delisted names: `MARKET_STATUS == 'DLST'` (history survives to delist date).
4. Adjustment policy explicit: `adjustmentFollowDPDF` etc. (data-catalog.md BDH table).
