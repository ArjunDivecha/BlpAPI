# Derivatives-tail research: CDS / FX vol / credit OAS / futures (deep-researcher agent, 2026-08-27)

Key distinction (verified): "Datastream" = DSWS-addressable time-series DB vs Datastream Data Loader (DDL) bulk feed. Catalogue pages naming DDL ≠ DSWS-addressable.

1. SOVEREIGN CDS — IN DATASTREAM (high conf). 2,532 CDS series, 68 countries, 127 sovereign (Forbes et al. 2020 via Datastream); tenors 0-30Y incl. 1Y. Vendor splice: CMA through 2010-09-30 (data from 2003), Refinitiv composite after — continuous 2005+ series requires splicing across the break (mapping file exists). Navigator: "Bond indices & CDS → Credit Default Swaps"; example GBG5EAC (UK 5Y). Post-2014 ISDA definition handling UNRESOLVED. Separate product: LSEG Composite CDS (~300k RICs, 2001+).

2. FX — forwards/NDFs IN DATASTREAM (high conf): spot/fwd/NDF from 80+ sources, WM/Refinitiv default, history to 1950. VOL SURFACES = SEPARATE PRODUCT "Options – FX Option Volatility Surfaces": ATM + 10D/25D RR + BF, ~30,000 RICs, history from 2006 (matches need), delivery incl. DDL — NOT evidently DSWS-addressable; Navigator has no FX-vol category (absence-based, moderate conf). EM pair coverage INFERRED likely, unverified.

3. CREDIT OAS — LARGELY UNRESOLVED (low conf). CDX/iTraxx on-the-run NOT in Datastream post-2010 (Princeton, single-source); broker CDX/iTraxx = separate catalogue product (2001+). ICE BofA in Datastream today: UNKNOWN — no source either way; NOTE: FRED will cut ICE BofA series to 3-yr windows starting April 2026 (verified) — the free fallback is dying too. iBoxx in Datastream: unknown. MUST resolve via Navigator/LSEG account query.

4. FUTURES — IN DATASTREAM (high conf on mechanics). Continuous series mnemonics XXX+CS/CT+roll code; SIX selectable roll rules (00 first-day-of-month, 01 last-trading-day, 02 weighted-volume, 03 volume-crossover, 04 price-index, 05 average). OHL+Settlement; synthetic Thomson-calculated. Individual contract months addressable by expiry. UNKNOWN: dedicated 2nd-position series, 12-deep term structure, coverage of the ~60-contract list.

Biggest unresolved: (1) ICE BofA/iBoxx OAS; (2) FX vol EM pairs + DSWS addressability; (3) CDS 2010 splice usability; (4) futures depth/breadth.
