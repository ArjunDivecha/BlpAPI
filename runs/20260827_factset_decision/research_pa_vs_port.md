# FactSet PA vs Bloomberg PORT (deep-researcher agent, 2026-08-27)

Method caveat: session WebSearch budget exhausted; findings rest on PRIMARY sources (FactSet
GitHub enterprise-sdk, factset.com, insight.factset.com, SEC EDGAR). Practitioner comparisons,
pricing, and switching stories = UNRESOLVED (no forum/WSO/QuantNet reachable).

## VERDICT: yes on capability, unresolved-leaning-no on access to an individual.

### Capability — PA matches or exceeds PORT
- Brinson-Fachler two/three-factor + currency effect; interaction handled explicitly. MATCH.
- Risk-based attribution run SIMULTANEOUSLY with Brinson (decompose excess return to active factor
  exposures). MATCH/EXCEEDS.
- Custom groupings via groups[] (sector, country, mkt-cap bins, dividend yield, custom themes).
- Benchmark-relative via benchmarks[]; multi-currency via currencyisocode.
- holdingsmode: B&H / TBR / OMS / EXT / VLT (transaction-based vs buy-and-hold).
- Ex-ante risk + tracking-error decomposition via Open:Risk API (from-holdings, factor_grouping).
- Risk model CHOICE (FactSet proprietary Daily Global/US/Europe, MAC/Cognity; Axioma/Barra/
  Northfield exist as separate optimizer SDKs) — exceeds PORT's Bloomberg-only model.
  ⚠️ Open:Risk requires BOTH a risk-model subscription AND a vendor-specific Open:Risk API
  subscription — separately licensed per vendor.
- Multi-period linking: exists, but the algorithm (Carino/Menchero/GRAP) is not publicly documented.

### THE DECISIVE ADVANTAGE: PA is fully programmatic; PORT is GUI-only
POST /analytics/engines/pa/v3/calculations → poll /status → GET /units/{id}/result
Python: pip install fds.sdk.PAEngine (OAuth2 or API key); results as STACH protobuf.
Companion engines: SPAR (returns-based style), Vault (performance history), Open:Risk (ex-ante).
2026: a Portfolio Analytics MCP server exists for LLM-native access.
⚠️ OLD SDK fds.analyticsapi.engines is EOL 2026-08-31 (4 days out) — start on fds.sdk.PAEngine.

### Position loading — solved, and better than a custodian feed
OFDB API v3 (writable holdings store) or Model Portfolio API v3 (PUT models). No named Schwab/IBKR
connector, but he can push positions daily from existing Python. FactSet also offers nightly
custodian/prime-broker feeds.

### THE BLOCKER: commercial, not technical
- No individual sales channel found in any public source. FactSet FAQ: performance/attribution
  "designed for performance teams at asset managers or asset servicers." 10-K client list is all
  institutional.
- FY2025 10-K: organic ASV $2,370.9M / 8,996 clients / 237,324 users → **~$264K avg per CLIENT,
  ~$10K avg per USER**. Client count "includes clients with ASV of $10,000 and above" — a
  REPORTING THRESHOLD, not a stated contract minimum.
- Minimum viable config = Workstation seat + PA module + PA Engine API entitlement + OFDB/Portfolio
  API + (optional) Open:Risk + risk model. Each a separate line item. Pricing UNRESOLVED.

### ✅ VERIFIED BY PRIMARY SOURCE: FactSet's fiscal year ends AUGUST 31
SEC EDGAR FY2025 10-K accession filename `fds-20250831.htm` → FY ends Aug 31. FY2026 therefore
ends **2026-08-31 — four days from today.** Sales organisation is at peak end-of-fiscal-year
flexibility RIGHT NOW.

### Next action per agent: request a FactSet trial and ask the rep two questions no public source
answers — (a) minimum viable bundle for ONE user with PA + PA Engine API; (b) is Open:Risk with a
FactSet equity model included or separate?
