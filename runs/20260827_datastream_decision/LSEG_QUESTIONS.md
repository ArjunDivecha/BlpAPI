# Questions for LSEG pre-sales (get answers in writing)

Context to give them: single commercial user, quant research, EOD data only, Python/API access
required from macOS and cloud, ~10M datapoints/month ceiling is fine, no real-time needs.

## Configuration & pricing (itemized, each line separately)
1. Does a commercial **standalone Datastream feed licence** (DSWS access without a Workspace
   seat) still exist post the October 2025 Workspace migration? Price?
2. If Workspace-carried: cheapest Workspace tier that carries the **Datastream add-on** and
   **DSWS API** entitlement. Price for seat + add-on + API.
3. **DSWS datapoint tier**: is 10M/month the standard allowance; cost of higher tiers.
4. Which licence permits **storing/databasing** the data and using it from cloud servers?
5. Add-on prices and what each includes:
   a. **I/B/E/S full history** (1976 US) vs the 18-month Premium window — and confirm stored
      consensus history is monthly snapshots only.
   b. **Worldscope** in Datastream, and separately **Worldscope/LSEG Point-in-Time
      Fundamentals** — is PIT addressable by Datastream mnemonic/DSWS, or only
      DataScope/QAD rails?
   c. **S&P Global PMI** (mfg ~30 countries + services) inside Datastream.
   d. **FTSE Russell constituent lists** — entitlement needed? Russell 1000 dated lists?
      Anything before May 2005? Does raw DSWS accept dated list mnemonics (LFRUSS3L0106)?
   e. **Lipper**: TASS hedge-fund database current status (in writing), active + graveyard
      counts, monthly returns from 2000; Lipper Fund Flows (ETF flows) pricing.
   f. **FX Option Volatility Surfaces** product: is it DSWS-addressable or DDL-only; are EM
      pairs (BRL, KRW, TWD, INR, IDR, MYR, PHP, CLP, TRY, ZAR) included; price.
   g. **Agency credit ratings history** (S&P/Moody's/Fitch, sovereign LC+FC, 20y monthly):
      which product carries it (Workspace TR.IssuerRating? DataScope?), pass-through fees.
   h. **GICS** entitlement within LSEG products, or confirmation that ICB/TRBC are the natives.
6. **Economic release calendar with consensus** (actual + Reuters Poll median + release
   timestamp, history to ~2015): confirm this requires Workspace/LSEG Data Library (desktop
   running) — is there any server-side/API-only route?

## Content confirmations (yes/no + history start)
7. ICE BofA US HY / IG index **OAS** series in Datastream today (post the ICE licensing
   changes) — or iBoxx USD liquid HY/IG spread alternatives.
8. Sovereign CDS: post-2014-definition contracts as separate series? Is the pre/post-2010
   CMA→Refinitiv composite splice documented and mappable?
9. Reuters Polls: calendar-year-specific GDP/CPI consensus series per country — mnemonics,
   update cadence, history depth, DSWS-addressable?
10. Exchange foreign-investor flow aggregates: Korea (KOSPI/KOSDAQ), Taiwan, Thailand,
    Philippines, Indonesia — daily, in Datastream?
11. ETF **shares outstanding** daily history and NAV/TNA as Datastream datatypes (not
    Workspace TR.Fund* fields) for US-listed ETFs.
12. VIX3M and MOVE index carriage.
13. Citi Economic Surprise indices, or any LSEG surprise-index family.
14. Futures continuous series: 2nd-position series availability, term-structure depth (12
    contract months), coverage list for energy/metals/ags/rates/equity-index/FX.
15. Trial access: 2-4 weeks of DSWS API trial to run a 15-series acceptance test.
