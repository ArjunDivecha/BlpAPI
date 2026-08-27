# Pricing / limits / longevity research (deep-researcher agent, 2026-08-27)

## Pricing
- Bloomberg Terminal single seat: $31,980/yr VERIFIED (eff. Jan 2025, NeuGroup; 6.5% increase, 2-yr cadence → next likely Jan 2027). The 6.5% also applied to data licenses.
- LSEG Datastream commercial single-user price: NOT publicly discoverable. Academic site licences £31k-£37k (UK Contracts Finder) — different regime, not comparable.
- Datastream is now delivered as an ADD-ON to a Workspace seat (moved Oct 2025; Purdue/Laurier library guides). Commercial standalone feed licence existence unverified.
- Workspace price: aggregator figures only ($1.5-3k/user/mo; ~$22k full, ~$3.6k stripped) — do not budget against.
- I/B/E/S, Worldscope, Lipper, PMI, Russell constituent add-on pricing: quote-only, nothing published.

## DSWS limits — VERIFIED primary (LSEG usage-stats PDF)
- 10M datapoints/month HARD cap; over → denied access until month rollover; no overage fee published; DS.USERSTATS self-metering.
- Per request: 50 instruments, 50 datatypes, instruments×datatypes ≤ 100; bundle 20 sub-requests / 500 items.
- "There is no limit on history or frequency" — materially better than BBG for long histories.
- Doc is "Desktop" tier; enterprise/feed cap unresolved.

## Longevity
- Eikon withdrawn 2025-06-30; Datastream NOT mentioned. Workspace release notes through Aug 2026 show active Datastream development; Datastream cited as data source for LSEG Deep Research agent. DSWS catalog has no deprecation notice (sits under /eikon/ URL path — weak warning). Pattern = carrier migration (Advance→Eikon→Workspace), never content retirement. lseg-data library cannot connect to DSWS (no migration path visible). DatastreamPy last confirmed 2.0.30 (May 2024; PyPI fetch possibly stale).

## Bloomberg side — VERIFIED
- 500k hits/day; monthly unique-security cap UNDISCLOSED (~4-5k identifiers guidance via HSG); no self-check before breaching; #N/A Limit/Review errors.
- Desktop API must run on same machine as Terminal; Server API text prohibits databasing/downstream systems; DL "$5-50k/yr" B-PIPE "$2-3k/mo" figures are SEO-grade, low confidence.

## Comparison: DSWS cap is explicit + self-checkable vs BBG undisclosed + breach-severe. Decision hinges on LSEG itemised quote: Workspace seat + Datastream add-on + DSWS entitlement/tier + each content add-on.
