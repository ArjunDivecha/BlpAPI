# Bloomberg negotiation intel (deep-researcher agent, 2026-08-27)

Method caveat: session WebSearch budget was exhausted; agent worked via direct URL fetches + a
curl scraper. FT/Reddit/WSO unreachable, so anecdotal evidence is thin. Primary-source contract
text was obtained and is saved locally at
runs/20260827_datastream_decision/source_bloomberg_terminal_contract_oceanside_2013.txt
(City of Oceanside public records, Mar 2013 — Bloomberg's standard form).

## VERIFIED from Bloomberg's own agreement text (I re-verified these clauses directly)
- "The Schedule Term shall be automatically renewed for successive two-year periods unless SR or
  SP elects not to renew by giving **not less than 60 days' prior written notice** to the other."
- "...the charges payable ... for such renewal period shall be **calculated at the prevailing
  rates then offered**" → auto-renewal imports whatever increase is live. A rate lock is therefore
  a genuine contract-visible amendment, not a courtesy.
- Multi-terminal snap-back: "at such time as the network is no longer shared, or multiple
  terminals are no longer leased, the fee ... shall be increased to the prevailing rate for
  Services provided on an unshared or single terminal basis."
- Circuits/routers: "the charges for such circuits or routers are **not guaranteed** for the term";
  changes on 90 days' notice; "SR may terminate circuits or routers for network access upon 90
  days' advance written notice." → removable dollars.
- Early termination: subscriber may terminate on >=60 days' notice "and upon payment of the
  charges set forth in paragraph 3" — notice does NOT avoid the term's charges.
- Trial instrument exists: BLOOMBERG TRIAL LICENSE TERMS OF SERVICE (service.blpprofessional.com/trial/en.pdf).
- Bloomberg Anywhere is billed on the same line as the terminal (not a separate upsell);
  **BQuant Desktop is included with Bloomberg Anywhere** (professional.bloomberg.com BQuant page).
⚠️ SCOPE: 2013 municipal form. Structure corroborated elsewhere, but Arjun's actual personal-
subscription agreement may differ — get his own contract.

## VERIFIED pricing/limits
- $31,980 single / $28,320 multi-terminal ($3,660 = 11.4% gap); +6.5% eff. Jan 2025, +9.6% 2023;
  formula = "weighted global inflation over prior two-year period"; the 6.5% also hit data
  licenses and B-PIPE. (NeuGroup, Oct 2024)
- Columbia Univ (upd. Jun 2026): 500k hits/day; monthly cap proprietary + unique-security based;
  **"Bloomberg recently changed its policy and no longer extends data limits for educational
  subscriptions"** and the Help Desk "will NOT increase the data limit."
- HSG (Mar 2026): "not to use more than 4000 to 5000 unique identifiers per month"; a security
  consumed once doesn't count again that month; "no way to circumvent this hard-coded cap";
  3,500 concurrent real-time fields.
- Increase cadence: announcement letters precede Jan effective dates; the Jan 2025 increase was
  announced Oct 9 2024. → A Jan 2027 increase is likely, announced ~Oct 2026, **not yet issued as
  of 2026-08-27**.

## Judgments
- No verified case of a single-seat commercial subscriber getting a list-price discount (honest
  gap, not proof of absence).
- ⚠️ Vendr / costbench / godeldiscount / pricingnow figures (volume tiers, "2-yr unlocks 3-5%",
  setup fees, early-termination percentages) are SEO-grade and contradict verified data. DO NOT
  quote them to Bloomberg.
- Data License / B-PIPE / EAP dollar ranges remain UNRESOLVED; the "$5-50k DL / $2-3k mo B-PIPE"
  figures are uncorroborated. Do not budget against them.
- No verified FactSet or Capital IQ per-seat price obtained → he has no external anchor without
  actually requesting a quote.

## Winnable vs waste of breath
WINNABLE: rate lock/cap through the next increase (best realistic win); stripping circuits/
routers/leased hardware; trial or extended evaluation before signing; getting the monthly cap
documented in writing.
LOW ODDS BUT ASK: multi-terminal rate on one seat ($3,660/yr).
WASTE OF BREATH: raised Desktop API limits (documented refusal); list-price discount on one seat;
waived early-termination charges.
MUSTS: (1) diarize the 60-day non-renewal notice at renewal-minus-90 and send written notice
regardless of intent — it converts auto-renewal into a negotiation; (2) pair the monthly-cap
question with a Data License quote request, since Bloomberg's documented answer to "more data" is
a different product, not a bigger entitlement.
