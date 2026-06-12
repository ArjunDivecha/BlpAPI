# BQL Extended Reference — Functions, Curves, CDS, Ratings, Returns, Universes

Source: sbctreasury/bloomberg-mcp (MIT), 17 reference files + 27 verified test queries.
Integrated 2026-06-12. Complements `bql.md` (EXCEL unlock, capacity, fund screening patterns).

✅ **Verified over OUR DAPI bridge (live audit 2026-06-12):** `cds()`, `axes()`,
`calendar(type=ECONOMIC_RELEASES)`, `curveMembers()`, and the `group()` big-response fix all
work through the Parallels connection with the EXCEL unlock (`research/bloomberg_discovery.py`).

---

## CRITICAL SYNTAX CORRECTIONS (verified against live Bloomberg)

These are the most common BQL errors — Bloomberg's error messages don't help:

| WRONG (errors silently or gives bad results) | CORRECT |
|---|---|
| `yield(type=ytw)` | `yield(yield_type=YTW)` |
| `duration(type=modified)` | `duration(duration_type=modified)` |
| `spread(type=oas)` | `spread(spread_type=OAS)` |
| `bondsUniv(COUNTRY='US', SECURITY_TYP='Corp')` | `bondsuniv(Active)` then `filter()` |
| `rating(source=SP) >= 'AA-'` | `rating(source=SP).source_scale <= 4` |
| `bondsUniv('active')` (capital U) | `bondsuniv(Active)` (lowercase, no quotes on Active) |
| `get(px_last)` on a huge universe → "Response for px_last is too large" | wrap in `group()`: `get(group(px_last))` — aggregates server-side, compresses the series footprint |

---

## Universe Functions

### Equity
```bql
members('SPX Index')                          # index members (current)
members('SPX Index', dates=2023-06-30)        # PIT membership
equitiesUniv(['active','primary'])            # all active primary equities
filter(equitiesUniv(['active','primary']), cur_mkt_cap(currency=usd)>100B)
peers('AAPL US Equity')                       # GICS peer group
top(members('INDU Index'), 5, cur_mkt_cap)    # top 5 by mkt cap
```

### Fixed Income
```bql
bondsuniv(Active)                             # all active bonds (lowercase, no quotes on Active)
debtUniv(ACTIVE)                              # bonds + loans + munis + preferreds
loansUniv('active')
municipalsUniv(ACTIVE)
mortgagesUniv(ACTIVE)
preferredsUniv(ACTIVE)

# Issuer chain functions:
bonds('AAPL US Equity')                       # all AAPL bonds
loans('AAPL US Equity')
debt('AAPL US Equity')
cds('AAPL US Equity', tenor=5Y)               # CDS contracts for AAPL

# Filter on top of universe (since bondsuniv takes no named params):
filter(bondsuniv(Active), crncy=='USD' and amt_outstanding(currency=usd)>1B)
filter(bondsuniv(Active), rating(source=SP).source_scale <= 4)  # IG only (BBB-/Baa3 and above)
```

### Set Operations
```bql
union(members('SPX Index'), members('INDU Index'))
intersect(members('SPX Index'), members('NDX Index'))
setDiff(members('SPX Index'), members('NDX Index'))
```

### Saved Screens / Entity Translation
```bql
screenresults('MY_SAVED_SCREEN')              # results from SRCH<GO> saved screen
fundamentalTicker('AAPL US Equity')           # fundamental entity
issuerOf('AAPL US Equity')                    # parent issuer
```

---

## Fixed Income Analytics — Verified Parameter Names

### yield()
```bql
yield(yield_type=YTW)                  # yield to worst (default)
yield(yield_type=YTM)                  # yield to maturity
yield(yield_type=YTC)                  # yield to call
yield(yield_type=YTP)                  # yield to put
yield(yield_type=CON)                  # yield to convention
yield(yield_type=CUR)                  # current yield
```

### duration()
```bql
duration(duration_type=Spread)         # spread duration (default)
duration(duration_type=modified)       # modified duration
duration(duration_type=Macaulay)       # Macaulay duration
duration(duration_type=Effective)      # effective duration (for callables)
```

### spread()
```bql
spread(spread_type=OAS)                # option-adjusted spread (default)
spread(spread_type=Z)                  # z-spread
spread(spread_type=ASW)                # asset swap spread
spread(spread_type=I)                  # interpolated spread
spread(spread_type=BMK)                # benchmark spread
spread(spread_type=G)                  # G-spread
```

### Other analytics
```bql
risk()                                 # risk measure
dv01()                                 # dollar value of 01
convexity()                            # bond convexity
price(side=Bid, pricing_source=BVAL)   # price with source/side
```

All analytics accept: `side=Bid|Mid|Ask`, `pricing_source=BVAL|BGN|TRAC|CBBT|...`, `dates=...`

### Verified test query (from sbctreasury test 07):
```bql
get(name, cpn, maturity,
    yield(yield_type=YTW),
    duration(duration_type=modified),
    spread(spread_type=OAS))
for('EH469710 Corp')
```

---

## CDS via BQL

Use `cds()` universe function + `cds_spread()` or `px_last()`.

```bql
# Current 5Y spread (default tenor=5Y)
get(cds_spread(pricing_source=CBIN)) for(cds('JPM US Equity'))

# 10Y spread
get(cds_spread(pricing_source=CBIN)) for(cds('JPM US Equity', tenor=10Y))

# Historical CDS spread series
get(cds_spread(dates=range(-30D,0D), fill=prev)) for(cds('JPM US Equity'))

# Direct CDS ticker (alternative to using cds() function)
get(cds_spread(pricing_source=CBIN)) for('CJPM1U5 Curncy')
```

CDS tenors: `1Y, 2Y, 3Y, 4Y, 5Y, 6M, 7Y, 10Y`

Bloomberg CDS pricing sources:
- `CBBT` — Composite Bloomberg Bond Trader
- `CBIN` — BBG CDS Intra NY
- `CBIL` — BBG CDS Intra LN
- `CBIT` — BBG CDS Intra TK
- `CBGN` — BBG CDS 5:15PM NY (EOD)
- `CBGL` — BBG CDS 5:15PM LN
- `DRSK` — Bloomberg Models CDS

---

## Credit Ratings via BQL

### rating() data model
```bql
# Basic rating
get(rating(source=SP)) for('EH469710 Corp')          # S&P issue rating
get(rating(source=MOODY)) for('EH469710 Corp')       # Moody's
get(rating(source=BBG)) for('EH469710 Corp')         # Bloomberg composite

# Issuer-level rating (from equity ticker)
get(rating(source=SP, type=issuer)) for('JPM US Equity')

# Historical ratings (back to 2007 for corps/govts)
get(rating(source=SP, dates=range(-5Y,0D, frq=M))) for('EH469710 Corp')

# Rating outlook (historical back to ~10 years)
get(rating_outlook(source=SP, dates=range(-5y,0d, frq=m))) for('IBM US Equity')
```

### Numeric rating scale filtering (NOT string comparison)
```bql
# IG filter: BBB-/Baa3 and above
filter(bondsuniv(Active), rating(source=SP).source_scale <= 4)

# HY filter: BB+ and below
filter(bondsuniv(Active), rating(source=SP).source_scale >= 5)
```

### Supported rating sources (19 CRAs):
`SP, MOODY, FITCH, BBG, AMBEST, CHENGXIN, CHINA_LOCAL, DBRS, FELLER, FIX_SCR, ICRA, JCR, KIS, KOREA, LIANHE, NICE, PEFINDO, RI, SBCR`

⚠️ Bloomberg's issuer-level composite (`BBG` source) covers 4,500+ unique issuers and 140,000 active bonds back to 2007. Sovereign bonds use unsolicited ratings — use issuer-level composite to fill gaps.

⚠️ `rating()` on yield `... Index` tickers silently returns nothing — use `GT***Y Govt` generics
(see proven-tickers.md and lessons.md).

---

## Curve Analytics

### Sovereign curves
Curve tickers from SECF<GO> (Curves tab). Prefix `YCGT` = sovereign actives.

```bql
# Full term structure
get(id().tenor, id().year_fraction, rate(side=Mid).value)
for(curveMembers(['YCGT0025 Index']))
with(dates=2023-06-30)

# Single tenor
get(id().tenor, rate(side=Mid).value)
for(curveMembers(['YCGT0025 Index'], tenors=3Y))

# Tenor range
get(id().tenor, rate(side=Mid).value)
for(curveMembers(['YCGT0025 Index'], tenors=range(2Y,10Y)))
with(dates=2023-06-30)

# Zero rates (type=Zero, sovereign only)
get(id().tenor, rate(type=Zero, side=Mid).value)
for(curveMembers(['YCGT0025 Index']))
```

### Key sovereign curve tickers
```
YCGT0025 Index  = US Treasury Actives (I25)
YCGT0022 Index  = UK Gilts (I22)
YCGT0016 Index  = Germany Bunds (I16)
YCGT0040 Index  = Italy BTPs (I40)
YCSW0490 Index  = USD SOFR swap curve
```

### BVAL curves (1,000+ issuer + sector curves)
```
BVSC0075 Index  = USD US Corporate BBB+/BBB/BBB- BVAL Yield Curve
BVSC0484 Index  = USD US Treasury Bills & Bonds BVAL Yield Curve
BVSC0xxx Index  = other BVAL curves (find via CRVF<GO>)
```

### Curve spread strategies
```bql
# 2s10s spread (US Treasuries)
get(curve_strategy(strategy_type=spread, tenor_1=2Y, tenor_2=10Y))
for(['YCGT0025 Index'])

# Butterfly: 2s5s10s
get(curve_strategy(strategy_type=butterfly, tenor_1=2Y, tenor_2=5Y, tenor_3=10Y))
for(['YCSW0490 Index'])

# Historical 2s10s spread
get(curve_strategy(strategy_type=spread, tenor_1=2Y, tenor_2=10Y))
for(['YCGT0025 Index'])
with(dates=range(-6M, 0D))
```

### Curve interpolation / regression
```bql
# Piecewise-linear interpolation at 4.5Y (duration-based)
let(#c=curveMembers(); #x=value(id().year_fraction, #c, mapby=lineage);
    #y=value(rate, #c, mapby=lineage);)
get(interpolation(#x, #y, 4.5, PIECEWISE_LINEAR))
for(['YCGT0025 Index'])
with(dates=2023-06-30)

# NSS regression (fit issuer curve, interpolate at 5Y)
let(#criteria=AMT_OUTSTANDING > 1B AND CPN_TYP==FIXED AND CRNCY==USD;
    #x=value(duration, filter(bonds(), #criteria));
    #y=value(yield, filter(bonds(), #criteria));)
get(regression(#x, #y, 5, NELSON_SIEGEL_SVENSON))
for(['IBM US Equity'])
```

---

## Total Return & Return Series

```bql
# Total return (holding period)
get(total_return(calc_interval=range(-1M,0D))) for('AAPL US Equity')

# With display as percent
get(total_return(calc_interval=range(-3M,0D), display_returns='Percent')) for('AAPL US Equity')

# Bond total return (no reinvestment)
get(total_return(calc_interval=range(-12M,0D), reinvestment_type='Fixed', reinvestment_rate=0,
    display_returns='Percent')) for('EC527035 Corp')

# Return series (period-over-period, weekly)
get(return_series(calc_interval=range(-1M,0D), per=W)) for('AAPL US Equity')

# Risk/return metrics for funds
get(volatility(calc_interval=range(-1Y,0D), ann_factor=252)) for('SPY US Equity')
get(sharpe_ratio(calc_interval=range(-1Y,0D), risk_free_ticker='USGG3M Index')) for('SPY US Equity')
get(ann_tot_return(calc_interval=range(-3Y,0D))) for('SPY US Equity')
```

---

## BQL Functions Reference

### Arithmetic
`abs(), ceil(), floor(), round(x,n), sign(), sqrt(), square(), mod(x,y), pow(x,n) / x^n, ln(), log(), exp(), negation() / -x, normal_dist(), normal_inv()`

### Statistical (single-security, time-series)
`sum(), count(), avg(), wAvg(x,w), min(), max(), median(), product(), corr(x,y), rsq(x,y), std(), var(), skew(), kurt(), zScore(), winsorize(x, threshold_type=STD, lower_limit=2, upper_limit=2), compoundGrowthRate(), cut(x,n), rank(), quantile(x,q), slope(x,y), intercept(x,y)`

### Cross-security grouping
`group(x [,by]), ungroup(f(group(x,by))), groupAvg(x [,by]), groupCount(x), groupMax(x), groupMedian(x [,by]), groupMin(x), groupRank(x), groupStd(x), groupSum(x), groupWAvg(x,w), groupZscore(x), groupCut(x,n), groupWinsorize(x)`

### Time-series accumulation
`cumAvg(), cumMax(), cumMin(), cumProd(), cumSum(), diff(x), net_chg(x), pct_chg(x), pct_diff(x, step=n), rolling(expr, iterationdates=range(...))`

### Date helpers
`today(), year(d), month(d), dayofweek(d), dayofmonth(d), date(y,m,d), range(-30D,0D), startOfMonth, startOfQuarter, startOfYear, endOfMonth, endOfQuarter, endOfYear, WTD, MTD, QTD, YTD`

### Filtering and conditionals
`filter(univ, predicate), top(univ, n, field), bottom(univ, n, field), if(cond, a, b), and / or / xor / not, ==, !=, <, <=, >, >=, between(x,lo,hi), in(x, [a,b,c]), all(series), any(series), matches(x, predicate)`

### Misc
`dropna(x), value(field, univ, mapby=lineage), mapby=lineage` (maps a field across a sub-universe back to the parent), `id().tenor, id().year_fraction, id().orig_ids, id().id_dates`

---

## Dealer Axes, Segments, Saved-SRCH-in-BQL (polars-bloomberg verified patterns)

### axes() — live dealer axes with depth/size (FI liquidity read)
```bql
let(#ax=axes();)
get(security_des, #ax)
for(filter(bondsuniv(ACTIVE),
    crncy()=='USD' and basel_iii_designation()=='Additional Tier 1' and country_iso()=='SE'))
```
Returns `#ax` = Y/N plus secondary columns ASK_DEPTH, BID_DEPTH, ASK_TOTAL_SIZE, BID_TOTAL_SIZE.
Useful filters shown: `basel_iii_designation()`, `country_iso()`, `crncy()`.

### screenresults() — run a saved Terminal SRCH inside a BQL for() clause
```bql
let(#dur=duration(duration_type=MODIFIED); #zsprd=spread(spread_type=Z);)
get(name(), #dur, #zsprd)
for(filter(screenresults(type=SRCH, screen_name='@COCO'),
           ticker in ['SEB', 'SHBASS']))
```
Two distinct routes to saved searches: this (BQL, composable with filter/analytics) vs the
BSRCH `//blp/exrsvc` ExcelGetGridRequest (raw grid; see data-catalog.md). Prefer BQL when you
want analytics on the results in the same call.

### segments() — segment-level fundamentals
```bql
let(#segment=segment_name();
    #revenue=sales_rev_turn(fpt=q, fpr=range(2023Q3, 2024Q3));)
get(#segment, #revenue)
for(segments('GTN US Equity', type=reported, hierarchy=PRODUCT, level=1))
```
Note the short fundamental params: `fpt` (=FA_PERIOD_TYPE) and `fpr` (=FA_PERIOD_REFERENCE)
accept quarter literals like `2023Q3`.

### HY maturity wall — group by computed keys
```bql
let(#mv=sum(group(amt_outstanding(currency=USD),
                  by=[year(maturity()), industry_sector()]));)
get(#mv)
for(members('LF98TRUU Index'))
```
`group(by=[...])` accepts a LIST of keys including computed ones (`year(maturity())`).

### Response shape note (raw blpapi / wrappers)
A BQL response is one table PER get-item (n items → n tables sharing ID/DATE columns), each
with its own secondary columns (DATE, CURRENCY, REVISION_DATE, AS_OF_DATE, PERIOD_END_DATE,
ORIG_IDS...). Join on ID (+DATE when time series). polars-bloomberg `BqlResult.combine()`
is the reference implementation of this join.

---

## Issuance & Market Sizing Fields

For market-sizing BQL against `bondsuniv(Active)`:
```
amt_outstanding(currency=EUR)/1B        # outstanding in billions
amt_issued(currency=EUR)/1B             # issued amount in billions
issue_dt                                # issuance date
market_classification                   # 'SSA', 'Financial Institutions', 'Corporate', etc.
classification_name(classification_scheme=BCLASS, classification_level=1)  # BClass level 1
classification_name(classification_scheme=BCLASS, classification_level=2)  # BClass level 2
classification_name(classification_scheme=BCLASS, classification_level=3)  # BClass level 3
rtg_sp_initial                          # S&P rating AT ISSUANCE (not current)
payment_rank                            # 'Sr Unsecured', 'Subordinated', etc.
crncy                                   # currency
cpn_typ                                 # 'FIXED', 'FLOATING', etc.
security_pricing_date                   # pricing date
year(issue_dt)                          # year of issuance (for group-by)
bics_level_1_sector_name                # BICS sector classification
```

---

## Verified 27 Test Queries (sbctreasury)

Quick-reference dispatch — copy and adapt:

| # | Domain | Query |
|---|---|---|
| 01 | Equity price | `get(px_last) for('AAPL US Equity')` |
| 02 | EPS annual | `get(is_eps(fa_period_type=A, fa_period_offset=0)) for('IBM US Equity')` |
| 03 | Historical prices | `get(px_last(dates=range(-5D,0D))) for('AAPL US Equity')` |
| 04 | Index screen by size | `get(name, px_last, pe_ratio) for(top(members('INDU Index'), 5, cur_mkt_cap))` |
| 05 | Rolling avg PE | `get(avg(dropna(pe_ratio(dates=range(-1Y,0D), fa_period_type=LTM)))) for('AAPL US Equity')` |
| 06 | Peers | `get(name, px_last, pe_ratio) for(peers('AAPL US Equity'))` |
| 07 | Bond analytics | `get(name, cpn, maturity, yield(yield_type=YTW), duration(duration_type=modified), spread(spread_type=OAS)) for('EH469710 Corp')` |
| 08 | Yield types | `get(yield(yield_type=YTW), yield(yield_type=YTM)) for('EH469710 Corp')` |
| 09 | Duration types | `get(duration(duration_type=spread), duration(duration_type=modified), duration(duration_type=macaulay)) for('EH469710 Corp')` |
| 10 | bondsuniv top | `get(name, cpn, maturity) for(top(bondsuniv(Active), 5, cpn))` |
| 11 | IG bond screen | `get(name, yield(yield_type=YTW), rating(source=SP)) for(top(members('LUACTRUU Index'), 5, yield(yield_type=YTW)))` |
| 12 | Issuer debt chain | `get(name, cpn, maturity) for(bonds('AAPL US Equity'))` |
| 13 | S&P rating | `get(rating(source=SP)) for('EH469710 Corp')` |
| 14 | Moody's rating | `get(rating(source=MOODY)) for('EH469710 Corp')` |
| 15 | BBG composite | `get(rating(source=BBG)) for('EH469710 Corp')` |
| 16 | CDS spread | `get(cds_spread) for(cds('JPM US Equity', tenor=5Y))` |
| 17 | Historical CDS | `get(cds_spread(dates=range(-30D,0D))) for(cds('JPM US Equity', tenor=5Y))` |
| 18 | Total return | `get(total_return(calc_interval=range(-1M,0D))) for('AAPL US Equity')` |
| 19 | Return series | `get(return_series(calc_interval=range(-1M,0D), per=W)) for('AAPL US Equity')` |
| 20 | Curve members | `get(id) for(curveMembers(['YCGT0025 Index']))` |
| 21 | Curve rate at tenor | `get(id().tenor, rate(side=Mid).value) for(curveMembers(['YCGT0025 Index'], tenors='5Y'))` |
| 22 | Fund universe count | `get(count(group(id, fund_typ))) for(fundsUniv(['Primary','Active']))` |
| 23 | Avg function | `get(avg(px_last(dates=range(-3M,0D)))) for('AAPL US Equity')` |
| 24 | Std deviation | `get(std(day_to_day_total_return(dates=range(-1Y,0D)))) for('AAPL US Equity')` |
| 25 | Group avg by sector | `get(groupavg(pe_ratio, gics_sector_name)) for(members('INDU Index'))` |
| 26 | Z-score ranking | `get(name, pe_ratio, groupzscore(pe_ratio)) for(members('INDU Index'))` |
| 27 | Issuance amount | `get(name, amt_outstanding, issue_dt, maturity) for(bonds('AAPL US Equity'))` |

---

## Key Index Tickers for BQL FI Work

```
LUACTRUU Index  = Bloomberg US Aggregate (IG universe)
LEGATRUU Index  = Bloomberg Global Aggregate
LF98OAS Index   = US HY OAS (1994+) — see bql.md and proven-tickers.md
LUACOAS Index   = US IG OAS (1990+)
BACR0 Index     = Bloomberg US Corp (use for ratings analysis examples above)
```

---

## Field Search

To find BQL field mnemonics you don't know:
1. `bloomberg_field_search(query="yield to maturity")` via MCP tool (if sbctreasury MCP is installed)
2. Deep link: `https://help.bquant.blpprofessional.com/bql/data-items/{CODE}`
3. `FieldSearchRequest` via `//blp/apiflds` (see `references/fields.md`)
4. `FLDS<GO>` on the Terminal — enter a security then search fields

Common quick-reference:
- Equity: `PX_LAST, PX_VOLUME, CUR_MKT_CAP, PE_RATIO, EV_TO_EBITDA, IS_EPS, SALES_REV_TURN, EBITDA, GROSS_MARGIN, RETURN_COM_EQY`
- FI: `YIELD, SPREAD, DURATION, CONVEXITY, DV01, CPN, MATURITY, AMT_OUTSTANDING, PAYMENT_RANK`
- CDS: `CDS_SPREAD, RSK_BB_IMPLIED_CDS_SPREAD`
- Funds: `FUND_NET_ASSET_VAL, FUND_TOTAL_ASSETS, FUND_BENCHMARK_PRIM, FUND_TYP, FUND_STRATEGY, FUND_GEO_FOCUS, FUND_ASSET_CLASS_FOCUS`
