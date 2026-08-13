# Proven Ticker Inventory — Known-Good Securities Verified in Production

Every ticker below has been pulled successfully in one of Arjun's repos. Re-use these instead of
guessing — the first pull of a NEW ticker is what costs monthly quota; repeats are free.
Primary source of truth for the country maps: `ASADO/scripts/collect_bloomberg.py` (hardcoded
dicts, last verified 2026-06) and `ASADO/scripts/loop/collect_sovereign_daily_bbg.py` (most
current corrections).

## Government bond yields (ASADO, 34-country T2 universe; full Terminal re-audit 2026-06-11)

Field is PX_LAST for `... Index` tickers; entries marked `(Govt)` are generic on-the-run
bonds — append ` Govt` and pull **YLD_YTM_MID** (PX_LAST there is the PRICE).

```
                2Y            5Y            10Y           30Y
Australia:      GACGB2        GACGB5        GACGB10       GACGB30
Brazil:         GTBRL2Y(Govt) GEBR5Y        GEBR10Y       —             (GEBR2Y dead 2026-06)
Canada:         GCAN2YR       GCAN5YR       GCAN10YR      GCAN30YR
Chile:          —             —             CLGB10Y       —             (NOT "CHILE10" — dead)
China (A/H):    GCNY2YR       GCNY5YR       GCNY10YR      GCNY30YR
Denmark:        GDGB2YR       GDGB5YR       GDGB10YR      —
France:         GFRN2         GFRN5         GFRN10        GFRN30
Germany:        GDBR2         GDBR5         GDBR10        GDBR30
Hong Kong:      —             —             —             —             (no liquid govvies)
India:          GIND2YR       GIND5YR       GIND10YR      —
Indonesia:      GIDN2YR       GIDN5YR       GIDN10YR      —
Italy:          GBTPGR2       GBTPGR5       GBTPGR10      GBTPGR30
Japan:          GJGB2         GJGB5         GJGB10        GJGB30
Korea:          GVSK2YR       GVSK5YR       GVSK10YR      GVSK30YR
Malaysia:       —             GTMYR5Y(Govt) GTMYR10Y(Govt) —           (MALAY* dead)
Mexico:         GMXN02YR      GMXN05YR      GMXN10YR      GMXN30YR
Netherlands:    GNTH2YR       GNTH5YR       GNTH10YR      GNTH30YR
Philippines:    —             GTPHP5Y(Govt) GTPHP10Y(Govt) —           (PHLGB* dead)
Poland:         POGB2YR       POGB5YR       POGB10YR      —
Saudi Arabia:   —             GTSAR5Y(Govt) GTSAR10Y(Govt) GTSAR30Y(Govt)
Singapore:      MASB2Y        MASB5Y        MASB10Y       —
South Africa:   GSAB2YR       GSAB5Y        GSAB10YR      —             (SAGB10Y dead)
Spain:          GSPG2YR       GSPG5YR       GSPG10YR      GSPG30YR
Sweden:         GSGB2YR       GSGB5YR       GSGB10YR      —
Switzerland:    GSWISS2       —             GSWISS10      —
Taiwan:         —             —             TPGBTW10      —             (Tullett Prebon feed)
Thailand:       GVTL2YR       GVTL5YR       GVTL10YR      —             (THAI* dead)
Turkey:         GTTRY2Y(Govt) GTTRY5Y(Govt) GTTRY10Y(Govt) —           (TURKBON* dead)
U.K.:           GUKG2         GUKG5         GUKG10        GUKG30
U.S.:           USGG2YR       USGG5YR       USGG10YR      USGG30YR
```
⚠️ **The `GSAB*` family is SOUTH AFRICA, not Saudi Arabia** (GSAB10YR = "South Africa Govt
Bonds 10 Year"; an earlier note here had it backwards — corrected after the 2026-06-11
SECURITY_NAME audit; ASADO's monthly panel carried South African yields under Saudi for years).
Saudi Arabia = `GTSAR*Y Govt` generics. ⚠️ Taiwan TPGBTW10 published PRICES not yields for
47 days in 2011 — sanity-guard yields to (-5, 100].

Sovereign ratings: rating fields (RTG_SP_LT_FC_ISSUER_CREDIT etc., see fields.md) exist ONLY
on the `GT***Y Govt` generic bonds, NOT on the yield `... Index` tickers — pulling ratings off
yield indices silently returns nothing (ASADO had zero rating rows for years because of this).

## Government bond issuer ROOTS (enumerated live via //blp/instruments govtListRequest, 2026-06-12)

For addressing INDIVIDUAL bonds (`UKT 4 ¼ 06/07/32 Govt` style) and `bonds()` chains — distinct
from the yield-index table above. Local-currency root / int'l-bond root / inflation-linked root:
```
Australia: ACGB/—/—        Brazil: BNTNF/BRAZIL/BNTNB     Canada: CAN/CANADA/—
Chile: —/CHILE/—           China: CGB/CHINA/—             Denmark: DGB/DENK/—
France: FRTR/—/—           Germany: DBR,OBL,BKO/—/—       India: IGB/—/—
Indonesia: INDOGB/INDON/—  Italy: BTPS/ITALY/—            Japan: JGB/—/—
Korea: KTB/KOREA/—         Malaysia: MGS,MGII/—/—         Mexico: —/MEX/MUDI
Netherlands: NETHER/—/—    Philippines: RPGB/PHILIP/—     Poland: POLGB/POLAND/—
Saudi: —/KSA,KSASUK/—      Singapore: SIGB/—/—            South Africa: SAGB/SOAF/SACPI
Spain: SPGB/—/SPGBEI       Sweden: SGB/—/SGBI             Switzerland: SWISS/—/—
Taiwan: TGB/—/—            Thailand: THAIGB/—/—           Turkey: —/TURKEY/—
UK: UKT/—/UKTI             US: T,B(bills)/—/TII
```
Full 1,515-bond enumeration: `outputs/discovery/govt_list.csv`. Note Germany's three maturities
buckets are separate roots (DBR=Bunds, OBL=Bobls, BKO=Schätze); US T=notes/bonds, B=bills.

## Sovereign 5Y CDS (ASADO, field PX_LAST, spreads in bp, sanity (0, 10000])

Pattern `[ISSUER] CDS USD SR 5Y [D14] Corp`. ⚠️ France/Italy/Poland/Spain/South Africa need the
**D14** (ISDA-2014) contract — pre-2014 contracts died; D14 history starts ~Sept 2014.
```
D14 required:  FRANCE, ITALY, POLAND, SPAIN, REPSOU (South Africa — NOT "SOAFR")
               e.g. "FRANCE CDS USD SR 5Y D14 Corp"
Pre-2014 OK:   AUSTLA (Australia), BRAZIL, CHILE, CHINAG (shared ChinaA/H), INDON (Indonesia),
               JAPAN, KOREA, MALAYS, MEXICO, PHILIP, SAUDI, THAI, TURKEY, VIETNM
               e.g. "BRAZIL CDS USD SR 5Y Corp"
No liquid CDS: Canada, Denmark, Germany, Hong Kong, India, Netherlands, Singapore, Sweden,
               Switzerland, Taiwan, U.K., U.S. (~15 of 34)
```

## 10Y inflation breakevens (ASADO — only 7 countries have liquid ILBs)
```
US: USGGBE10 Index    UK: UKGGBE10 Index    Germany: DBIBE10 Index    Japan: JYGGBE10 Index
France: JGFR10 Index  Italy: ITIBY10 Index  Canada: C90510Y Index (verify before reuse)
```

## OIS / 10Y swap rates (ASADO, `... Curncy`, 22/34 countries)
```
US: USSW10        EUR (FR/DE/IT/NL/ES): EUSA10    UK: BPSW10      Japan: JYSW10
Australia: ADSWAP10  Canada: CDSW10   Brazil: BCSW10   Denmark: DKSW10   India: IRSW10
Korea: KWSW10     Mexico: MPSW10     Poland: PZSW10   South Africa: SASW10
Sweden: SKSW10    Switzerland: SFSW10  Thailand: THSW10  Turkey: TYSW10
None: Chile, China, Hong Kong, Indonesia, Malaysia, Philippines, Saudi, Singapore, Taiwan, Vietnam
```

## Central-bank policy rates / WIRP anchors (ASADO, `... Index`, PX_LAST)
```
US/Fed: FDTR          Eurozone: EURR002W      UK: UKBRBASE      Japan: BOJDPBAL
⚠️ 2026-07-06: PORTEFCT/PPCBKRPO/TABIRATE/TRINT1W are DEAD; use POREANN (PL), PPCBON (PH),
TWBR (TW), TUBR1WRA (TR). Pull policy rates DAILY + resample (MONTHLY drops no-print months).
Australia: RBATCTR    Brazil: BZSTSETA        Canada: CABROVER  Chile: CHOVCHOV
China: CHLR12M        India: INRPYLDP         Indonesia: IDBIRATE  Korea: KORP7DR
Malaysia: MAOPRATE    Mexico: MXONBR          Philippines: PPCBKRPO  Poland: PORTEFCT
South Africa: SARPRT  Sweden: SWRRATEI        Switzerland: SZLTTR    Taiwan: TABIRATE
Thailand: BTRR1DAY    Turkey: TRINT1W
None: Denmark, Hong Kong, Saudi Arabia, Singapore, Vietnam
```

## ECFC consensus forecasts (ASADO, daily-updating economist consensus)
- GDP: `ECGD[ISO2] [YY] Index` — e.g. `ECGDUS 26 Index` = US 2026 GDP consensus
- CPI: `ECPI[ISO2] [YY] Index`
- ⚠️ Uses **ISO-2** codes: CN=China, JP=Japan, CH=Switzerland (NOT China!), GB=UK
- Fallback actual GDP YoY: `EHGD[BBGCODE]Y Index` (e.g. `EHGDUSY Index`)

## CPI YoY actuals (ASADO, `... Index`, PX_LAST — no uniform pattern)
```
US: CPI YOY        UK: UKRPCJYR      Germany: GRCP20YY   Japan: JNCPIYOY    China: CHCPIYOY
Australia: AUCPIYOY  Brazil: BZCPIYOY  Canada: CACPIYOY  Chile: CLCPIYOY    France: FRCPIYOY
HK: HKCPIY         India: INCPIYOY   Indonesia: IDCPIY  Italy: ITCPNICY    Korea: KOCPIYOY
Malaysia: MACPIYOY Mexico: MXCPIYOY  Philippines: PHCPIYOY  Poland: POCPIYOY
Singapore: SICPIYOY  South Africa: SACPIYOY  Spain: SPCPIYOY  Sweden: SWCPIYOY
Switzerland: SZCPIYOY  Taiwan: TWCPIYOY  Thailand: THCPIYOY  Turkey: TUCPIYOY
None found: Denmark, Netherlands, Saudi Arabia, Vietnam
```

## PMI (ASADO, S&P Global, pattern `MPMI[CC]MA/SA Index`, monthly)
- Manufacturing: `MPMIUSMA`, `MPMIDEMA`, `MPMICNMA`, `MPMIGBMA`, `MPMIINMA` … (28/34 countries)
- ⚠️ Japan breaks the pattern: `JNPMMAFI Index` (manufacturing)
- Services (`...SA`): only ~11 countries publish (US, UK, DE, FR, IT, ES, SE, AU, CA, CN, IN)
- None: Chile, Denmark, Switzerland

## Industrial Production YoY (ASADO regime_factor_selection, verified 2026-07-05, `... Index`, PX_LAST, MONTHLY)

34/34 T2 countries resolved (via //blp/instruments name search, not guessing — the
generic `[CC]IPIYOY` pattern only works for ~7 of them; each country's headline
IP-YoY release has an idiosyncratic ticker). ⚠️ Several plausible-looking tickers
are DISCONTINUED but still return a frozen stale PX_LAST (Netherlands `NEIPIYOY`
ends 2003, Thailand `THMPIYOY` ends 2010, Turkey `TUIPIYOY` ends 2009) — ALWAYS
recency-check the history (max date), never trust PX_LAST alone.
```
Australia:   AUIPMUY   (⚠️ ANNUAL only, 27 pts 1999+; AU has no monthly IP)
Brazil:      BZIPYOY%  (note trailing % in ticker; 2003+)   Canada: CAIPYOY (1999+)
Chile:       CHIPTOTY (2010+)      ChinaA/ChinaH: CHVAIOY (mainland, 1999+, ~monthly)
Denmark:     DEMFIPSY (mfg SA, 2001+)   France: FPIPYOY (1999+)   Germany: GRIPIYOY (1999+)
Hong Kong:   HKIPIYOY (⚠️ QUARTERLY, 2006+)   India: INBGIIPY (monthly, 1999+)
Indonesia:   IDMPIYOY (1999+)      Italy: ITPRWAY (1999+)   Japan: JNIPYOY (1999+)
Korea:       KOIPIYOY (1999+)      Malaysia: MAIPINDY (2013+)   Mexico: MXIPTYOY (1999+)
Netherlands: EUIPNLYY (Eurostat IP ex-construction YoY, monthly 2001+; national NL
             series is annual/dead — this Eurostat ticker is the monthly fix)
Philippines: VOPIMFGY (mfg Volume of Production YoY, 2018+)
Poland:      POISCYOY (sold industrial output YoY, 1999+)
Saudi Arabia:SRINGINY (IP General Index YoY, 2019+)   Singapore: SIIPYOY% (trailing %, 1999+)
South Africa:SFPMYOY (mfg production SA YoY, 1999+)    Spain: SPIOYOY (1999+)
Sweden:      SWIPIYOY (2000+)      Switzerland: SZIPIYOY (⚠️ QUARTERLY, 2005+)
Taiwan:      TWINDPIY (1999+)      Thailand: THMPIN2Y (production index NSA YoY, 2012+)
Turkey:      TUIOWDYY (IP WDA YoY, 1999+)   U.K.: UKIPIYOY (1999+)   U.S.: IP YOY (1999+)
US/NASDAQ/US SmallCap → "IP YOY Index"
Vietnam:     VIPITYOY (2011+)
```
- Uniform fallback family `EHIU[iso2]Y` = "Industrial Production Historical (YoY%)"
  exists cross-country but is ANNUAL (~27 pts) — use only when no monthly national
  series exists. `ECIU[iso2]` = economic FORECASTS (not actuals — do not use).
- NAME field truncates ~30 chars: Korea returns "South Korea IP-Mining/Manufact"
  (match stem `MANUFACT`, not `MANUFACTURING`).
- Map + pull log: ASADO/regime_factor_selection/pull_industrial_production_bbg.py
  (results/ip_ticker_map.json, ip_pull_log.csv).

## M2 money supply YoY (ASADO, patchy — only ~13 countries confirmed)
```
Confirmed: US: "M2 YOY Index"   China: CNMS2YOY   Japan: JMNSM2Y   Indonesia: IDM2YOY
Try both patterns per country: [CC]M2YOY Index, then [CC]MSM2Y Index
```

## Country ETFs (ASADO, all 34 verified with full daily history, `... US Equity`)
```
AU:EWA  BR:EWZ  CA:EWC  CL:ECH  CN-A:ASHR  CN-H:MCHI  DK:EDEN  FR:EWQ  DE:EWG  HK:EWH
IN:INDA ID:EIDO IT:EWI  JP:EWJ  KR:EWY  MY:EWM  MX:EWW  NASDAQ:QQQ  NL:EWN  PH:EPHE
PL:EPOL SA:KSA  SG:EWS  ZA:EZA  ES:EWP  SE:EWD  CH:EWL  TW:EWT  TH:THD  TR:TUR
UK:EWU  US:SPY  US-SmallCap:IWM  VN:VNM
```
ETF younger-inception gotchas: EDEN/INDA start 2012, ASHR 2013.
Daily fields: EQY_SH_OUT, FUND_NET_ASSET_VAL, FUND_TOTAL_ASSETS, SHORT_INT, SHORT_INT_RATIO.

## Aggregate/market-wide short interest (verified 2026-07-15, via //blp/instruments search)
```
US total mkt (2008+, semi-monthly): SIUSTOTL Index (level) / SDUSTOTL Index (days-to-cover)
                                     / SFUSTOTL Index (% of float)
NYSE only    (1991+, monthly):      NYSINYSE Index (level) / NYSIPRTS Index (% of shares out)
NASDAQ only:                        NASINASD / NASIR Index — DEAD, stopped 2012-03-31
US daily proxy (2013+, near-daily): CIEQUSSI Index (Citi constructed positioning index, ind.=100)
EU daily proxy (2016+, near-daily): GSPESHRT Index (Goldman "EU Short Interest")
```
No exchange-published aggregate SI exists for other markets (checked EU/UK/JP/HK/CA/KR/CN);
non-US proxy = per-country-ETF SHORT_INT above. Full writeup: lessons.md 2026-07-15 entry.

## Foreign investor equity flows (ASADO, exchange-sourced, daily, verified 2026-06-10)
```
Korea:       KPCPNTFR Index (KOSPI) + KQCPNTFR Index (KOSDAQ)  → KRW millions
Taiwan:      TAFINET Index (net); TAFIBUY/TAFISELL (gross)      → TWD millions
Thailand:    THIVNET$ Index                                     → already USD mn
Philippines: VUPHBNET Index                                     → already USD mn
Indonesia:   JASXFIBA (buy) − JASXFISA (sell)                   → IDR millions
India:       FIINNET$ Index (matches NSDL depository exactly)
FX converters: USDKRW, USDTWD, USDIDR Curncy
```
⚠️ Sanity: no real market has $20bn single-day foreign net flow — abort if violated.

## Volatility & credit (Market Top; extended ASADO 2026-06-11)
```
VIX Index (1990+)      VIX3M Index (2002+ on BBG; yfinance only has 2011+)
LF98OAS Index — US HY OAS, 1994+    LUACOAS Index — US IG OAS, 1990+
(Both beat FRED's BAMLH0A0HYM2/BAMLC0A0CM, whose free history silently shrank to ~3 years)
MOVE Index — ICE BofA rates vol, 2006+ verified    DXY Curncy — ICE dollar index spot
BBDXY Index — Bloomberg Dollar Spot, 2006+
```

## FX options surfaces (ASADO, verified all 36 tickers 2026-06-11, daily 2006+)

Patterns (all `... Curncy`, PX_LAST): `[PAIR]V1M` = 1M ATM implied vol;
`[PAIR]25R1M` = 25-delta 1M risk reversal. Verified 2026-06-12 for all 24 pairs:
`[PAIR]V1W` (1-week vol), `[PAIR]V3M` (3-month vol), `[PAIR]25B1M` (25-delta 1M butterfly).
1W−3M term slope turning positive = stress priced NOW (imminent scheduled event).
Works for ALL 24 T2 pairs including NDF Asia and the pegs:
```
EURUSD GBPUSD AUDUSD USDJPY USDCAD USDCHF USDSEK USDBRL USDCLP USDMXN
USDCNH USDHKD USDINR USDIDR USDKRW USDMYR USDPHP USDSGD USDTWD USDTHB
USDPLN USDZAR USDTRY USDSAR
```
- ⚠️ RR sign = base-currency calls minus puts. For USDXXX pairs, positive RR = premium on
  local-currency DEPRECIATION; for XXXUSD pairs (EUR/GBP/AUD) flip the sign for a consistent
  "local crash risk" orientation.
- Peg-stress reads: USDHKD vol (2019 peak 1.5) and USDSAR vol/RR are near zero in calm times —
  do not z-score them against a floor of exactly 0 history without min-std guards.
- No usable surface: DKK (EUR peg), VND (managed).

## FX 3M outright forwards / NDFs (ASADO, verified 2026-06-12, `[ROOT]3M Curncy`, PX_LAST)

⚠️ PX_LAST is the **OUTRIGHT forward** (same quote convention as spot), NOT forward points.
Annualized carry = (fwd/spot − 1) × 4 × 100 (flip sign for USDXXX pairs → positive = local
rates above USD).
```
Deliverable: root = the pair itself (EURUSD3M, USDJPY3M, USDMXN3M, USDDKK3M, ...)
NDF roots:   BCN=BRL  KWN=KRW  NTN=TWD  IRN=INR  IHN=IDR  MRN=MYR  PPN=PHP  CHN=CLP
             e.g. BCN3M Curncy = USDBRL 3M NDF outright
```
USDDKK forward works even though DKK has no options surface. Verified cross-section 2026-06:
TRY ~+34% ann. carry, BRL ~+9%, CHF ~−4%, HKD/SAR ≈ 0.
- BFIX benchmark fixings (spot/fwd/NDF, published every 30 min) exist as separate tickers —
  prefer for valuation marks over noisy intraday spot. (web research, unverified)
- CME FX **futures** roots (unverified): EUR/USD=ECA, JPY/USD=JYA, GBP/USD=BPA, AUD/USD=ADA
  (+month/year code); calendar spread = legs concatenated, e.g. `ECU4ECZ4 Curncy`.

## Corporate single-name CDS & credit indices (VERIFIED via live API audit 2026-06-12)

Credit index (CDX / iTraxx) grammar: `[FAMILY] [GRADE/REGION] CDSI [GEN|S<n>] [TENOR] Corp`
— all verified alive with live prints:
```
ITRX EUR CDSI GEN 5Y Corp     iTraxx Europe on-the-run 5Y          (52.2 bp)
CDX IG CDSI GEN 5Y Corp       CDX NA Investment Grade on-the-run   (50.5 bp)
CDX HY CDSI GEN 5Y Corp       CDX NA High Yield on-the-run         (108.25 — ⚠️ PRICE points,
                                                                    not bp: CDX HY quotes on price)
ITRX EUR CDSI S43 5Y Corp     specific series form (S43) verified  (40.9)
ITRXEBE Curncy                alias form verified — same print as the Corp GEN ticker
```
GEN rolls to the new series each March/September — continuous history but with roll jumps.

Single-name corporates use the sovereign grammar `[ROOT] CDS [CCY] SR [TENOR] [D14] Corp`:
- `MS CDS USD SR 5Y D14 Corp` verified (55 bp).
- ⚠️ **The CDS root is NOT always the equity ticker**: `JPM CDS USD SR 5Y D14 Corp` is
  INVALID — JPMorgan's root is `JPMCC` (ticker `CJPM1U5 Curncy` also exists). Resolve the
  root programmatically with the `CDS_SPREAD_TICKER_5Y` field (String, on the equity), or
  use BQL `cds('JPM US Equity', tenor=5Y)` — verified working over this bridge.

## CME FX futures (VERIFIED via live API audit 2026-06-12)
```
ECA Curncy = EUR/USD front future   JYA Curncy = JPY/USD   BPA Curncy = GBP/USD
ADA Curncy = AUD/USD                (all resolved to Jun26 front at audit time)
```
BFIX fixing tickers: format still unknown — `EURUSDT150 BFIX Curncy` is INVALID; discover
via SECF<GO> before use.

## Sovereign 1Y CDS (ASADO, verified 2026-06-12, tenor substitution)

Replace `5Y` with `1Y` in any verified 5Y CDS ticker (incl. D14 names): quoted for 18/20
ASADO CDS countries. No 1Y quote: Poland, Vietnam. 5Y−1Y slope INVERTING (1Y > 5Y) =
imminent-distress pricing (Greece-2011 / Turkey-2018 / Russia-2022 signature).

## ECO release tickers with survey history (ASADO, verified 2026-06-12)

Fields `ACTUAL_RELEASE` + `BN_SURVEY_MEDIAN` pull full history via plain BDH (surveys ~2015+).
CPI YoY / unemployment / Markit PMI tickers in the findatapy grid mostly work; **its GDP
tickers are nearly all dead** — verified GDP map (17 countries with BOTH fields) lives in
`ASADO/scripts/loop/collect_eco_surprise_bbg.py` (e.g. US `GDP CQOQ`, China `CNGDPYOY`,
Japan `JGDOQOQ`, Germany `GRGDPPGQ`, Brazil `BZGDQOQ%`). Poland unemployment = `POUER Index`.
No survey GDP: CA/CL/DK/IN/IT/NL/PH/CH/TW/TH/TR. No survey unemployment: DK/FR/ES/TH/TR.

## BQL historical sovereign rating anchors (ASADO, verified 2026-06-12)

`get(rating(source=SP|MOODY|FITCH, dates=range(-20Y,0D, frq=M))) for(issuerof('<anchor>'))`
— anchor = 5Y CDS contract where one exists (full FC issuer history 2015+, Moody's 2017+),
else `GT[CCY]10Y Govt`. Mexico/South Africa/Turkey GT generics resolve to NO entity (CDS
mandatory); Saudi via `SAUDI CDS...` (GTSAR resolves to an unrated Sukuk program); Hong Kong
has no usable anchor. Moody's gaps return string 'N.A.'. 33/34 T2 countries covered.

## Commodity futures curve generics (verified 2026-06-11, daily 2006+)
```
CL1/CL2 (WTI)  CO1/CO2 (Brent)  HG1/HG2 (copper)  GC1/GC2 (gold)  NG1/NG2 (natgas)  Comdty
```
Front/second spread = curve shape (backwardation/contango). ⚠️ CL1 printed -37.63 on
2020-04-20 — guard ratio math against zero/negative front prints.

## Benchmarks & universes (200-week-quality, BloomEconomicBook, Market Top)
```
RIY Index (Russell 1000)   RAY Index (Russell 3000)   SPX Index   SPTR Index (S&P 500 TR)
IQLT US Equity (intl quality ETF)   ACWX US Equity   ACWI US Equity
```
- Universe via `bds("RIY Index", "INDX_MEMBERS")` → ~1007 members as `"AAPL UW"` strings
- Point-in-time membership: `INDX_MWEIGHT_HIST` + `END_DATE_OVERRIDE` (NOT INDX_MEMBERS — see fields.md)

## Country-code cheat sheet (Bloomberg's codes are NOT consistent ISO)
```
Brazil=BZ (not BR)   Korea=KO (not KR)   Japan=JN (but JA in PMI!)   Switzerland=SW (general)
China=CH in many series but CN in ECFC/ISO-2 contexts; CH means Switzerland in ISO-2 contexts!
Turkey=TU (not TR) in CPI tickers
```
Always verify a new country ticker with a 1-security test pull before a batch run.

## Citi Economic Surprise indices (verified live 2026-07-12, daily 2003+, PX_LAST)
```
CESIUSD Index  CESIEUR Index  CESIEM Index  CESIG10 Index  CESICNY Index
```
(Family likely extends to CESIJPY/CESIGBP/CESIAUD/CESICAD etc. — 1-security test before batch.)

## Global bond & equity index futures generics (verified live 2026-07-12, daily 2000+)
```
Bonds (Comdty): TY1 (UST 10y)  TU1 (UST 2y)  RX1 (Bund)  JB1 (JGB)  "G 1" (Gilt, note space)
                XM1 (Australia 10y)  CN1 (Canada 10y)
Equity (Index): ES1 (S&P e-mini)  VG1 (EuroStoxx 50)  NK1 (Nikkei OSE)  HI1 (Hang Seng)  PT1 (TSX 60)
```
Pin rolls explicitly in production (see data-catalog.md custom-roll grammar).

## CME micro/e-mini futures — IBKR root → Bloomberg root (VERIFIED live 2026-07-28, BloombergGPT)

For each, the Bloomberg ticker `{root}{monthcode}{yeardigit} {sector}` resolved to a contract
whose LAST_TRADEABLE_DT and FUT_CONT_SIZE both matched IBKR's reported expiry+multiplier.
The month/year code is identical to the IBKR/CME globex localSymbol tail (e.g. IBKR M6AZ6 → Z6).
Note the Bloomberg root ≠ the CME/IBKR root for most of these — discovered via //blp/instruments
(instrumentListRequest) search on the product description.

  IBKR sym  product                       BBG ticker (Dec26/Sep26/etc.)   sector
  M6A       Micro AUD/USD (CME)           CRDZ6 Curncy                    Curncy
  MJY       Micro JPY/USD (CME)           MJYZ6 Curncy                    Curncy   (root matches IBKR)
  MHG       Micro Copper (COMEX)          MHCU6 Comdty                    Comdty
  MCL       Micro WTI Crude (NYMEX)       WMIV6 Comdty                    Comdty
  QG        E-mini Natural Gas (NYMEX)    EOU6 Comdty                     Comdty

Discovery method (copy for other futures): open //blp/instruments, instrumentListRequest with
query=product description (e.g. "MICRO AUD/USD"), yellowKeyFilter=YK_FILTER_NONE — returns the
BBG root. Then confirm the specific contract with ref() on FUT_CONT_SIZE + LAST_TRADEABLE_DT
against the broker's expiry/multiplier before trusting it. Single-digit year (Z6) resolves to
the active contract.
