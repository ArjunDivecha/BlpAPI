# FactSet API architecture & limits (deep-researcher agent, 2026-08-27)

Method: WebSearch exhausted; developer.factset.com is a JS SPA (unfetchable). Worked from FactSet's
OWN shipped source: FactSet/enterprise-sdk OpenAPI-generated SDKs (docstrings = same text the portal
renders), PyPI, GitHub metadata, SEC 10-K. Strong on technical facts, weak on commercial/contract.

## ✅ DESKTOP TETHER: SOLVED (verified)
REST at api.factset.com, OAuth2 client-credentials or API key. No same-machine requirement, no
local process, no VM. **A "Production User" subscription class exists, distinct from "Individual
User"** — server/application deployment is a PRICED TIER, not a licence violation. Categorical
opposite of Bloomberg Desktop API. This is the strongest single argument for the move.

## ✅ DATABASING: Standard DataFeed (SDF)
Bulk-file product whose purpose is loading FactSet content into the client's own database
(positioned as the modern replacement for FTP). Two commercial shapes:
- Content API — "interactive requests, **consumption-based pricing**"
- Bulk Data API — "zip file download locations for **production environments**, fixed cost-based pricing"

## ✅ FORMULA API = the BQL analogue (strongest technical finding)
- POST /time-series — array of **FQL formulas**; "sophisticated statistical, mathematical, logical
  and other complex operations on the data" server-side.
- POST /cross-sectional — **Screening formulas**, "optimized for a single point in time...
  extremely efficient for large universes."
- Ad-hoc universes IN the request (not pre-saved): universe="FG_CONSTITUENTS(SP50,0,CLOSE)",
  universeType EQUITY/DEBT, universeExclusion INACTIVE/SECONDARY/NONEQUITY.
- **ICSF (Iterated Cross-Sectional Functionality)** — cross-sectional across startDate/endDate/
  frequency, explicitly for BACKTESTING. Requires batch:"Y".
- ⭐ **Bloomberg tickers accepted as input** and translated to FactSet permanent IDs → materially
  eases migration. ⚠️ Included for Individual Users; **Production Users need additional access** —
  price this explicitly.
- ⚠️ Universal Screening API only runs SAVED screens (workstation in the loop) — use Formula API instead.

## ✅ RATE LIMITS (verified numbers) — a non-issue for his volume
- 10 req/s + 10 concurrent per user (Fundamentals, Estimates, Symbology, Funds, Entity, RBICS...)
- 25 req/s (FactSetPrices); some endpoints 10/min + 200/hr, or 10/s + 300/min
- Formula: sync timeout 29s; batch up to 30 min, expires 48h after completion
- Batch concurrency: Individual 5, Production 10. Batch requires Performance Package tier for
  Individual Users; all Production Users have it.
→ His 2,400 hits/day ≈ **4 minutes of sustained traffic at 10 req/s.**

## ⚠️ THE REAL QUOTA UNKNOWN: units/points budget
Metering mechanism verified via response headers: X-RateLimit-Limit-day / -Remaining-day,
X-RateLimit-Limit-604800 (weekly), **X-FactSet-Api-Units-Limit / -Remaining** ("maximum units limit
across all batches"), X-FactSet-Api-Points-Limit / -Remaining.
**Numeric values are NOT publicly documented — negotiated per contract.** State precisely: FactSet
meters daily/weekly request counts AND a units/points consumption budget. This is NOT "no cap."
→ Get the numbers in writing. (Contrast: Datastream publishes 10M datapoints/month.)

## ❌ LICENSING RIGHTS: UNRESOLVED — the material gap
A full-corpus grep across ~163 Python SDK packages for redistribution/storage/permitted-use/licence
language **returned nothing** (only technical `entitlement` API objects). Retained-storage scope,
redistribution tiers, and whether managing one's own capital counts as "internal use" or triggers a
commercial-use/derived-works clause are ALL contract-only. Must be settled in writing.

## SDK maturity
Auto-generated from OpenAPI, Apache-2.0, semver, 4 languages, 134 API products in Python.
Actively maintained (enterprise-sdk last push 2026-08-26). fds.sdk.Formula v5.0.0,
FactSetFundamentals v3.1.0, FactSetGlobalPrices v3.1.0.
⚠️ Only 6 open issues / 55 stars → small community; expect vendor support, not Stack Overflow.
⚠️ Major-version bumps (Formula v5, Fundamentals v3) imply repeated breaking changes.
⚠️ **Open bug (2026-07-30): FactSetEstimates `rolling-consensus` returns 200 with "data": null and
the SDK fails deserialization (ApiTypeError)** — that is exactly the endpoint that fixes the
Datastream estimates gap. Classic auto-generated-SDK brittleness.

## Cloud delivery: UNVERIFIED (report the negative)
FY2025 10-K contains ZERO mentions of Snowflake, Databricks, Standard DataFeed, or Open:FactSet —
only generic "cloud-based digital solutions" and "data feeds, as well as APIs". Snowflake/AWS/Azure
marketplace listings could not be confirmed (alternate search routes blocked). Treat as unverified,
NOT absent. Verified cloud-adjacent facts: SDF bulk delivery + FactSet Programmatic Environment
(FPE) hosted compute for submitting Python scripts/notebooks.

## Recommended next steps (agent's)
1. Ask for **Formula API + Standard DataFeed under a Production User subscription**; get storage /
   own-capital / redistribution rights in the contract text.
2. Get the NUMERIC units/points and daily limits in writing.
3. Prototype against /cross-sectional with ICSF — closest thing to the BQL workflow; the migration
   stands or falls on it.
4. Price Bloomberg-symbol resolution separately for Production Users.
