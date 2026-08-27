# FactSet pricing & negotiability (deep-researcher agent, 2026-08-27)

Method: practitioner forums (Reddit/G2/TrustRadius) unreachable this session. Evidence rests on
SEC filings + US federal procurement records (actual paid dollars) — a STRONGER base than the
anecdote tier that was lost.

## ⚠️ THE HEADLINE FINDING: FactSet may cost MORE than Bloomberg *for this user*
- Workstation + PA, no separate feed licence: **$22,000-$38,000/yr** (INFERRED, moderate conf).
- Add a Standard DataFeed / API licence: **$40,000-$65,000/yr** (INFERRED, low-moderate conf).
- WHY: **Bloomberg BUNDLES desktop API access into the $31,980. FactSet licenses feeds
  SEPARATELY.** Arjun's usage is API-dominant → he lands in the expensive configuration.
- Concrete warning: DHS award "FACTSET **DATA FEED** SUBSCRIPTION SERVICES **AND** FACTSET
  TERMINAL" = $108,000 / 2 yrs = **$54,037/yr**.
- The DataFeed minimum could not be verified. It is the single largest gap and it decides the case.

## VERIFIED federal contract anchors (award totals verified; per-seat division inferred)
| Contract | Amount | Period | Annualised |
|---|---|---|---|
| Treasury — "PREMIUM WORKSTATIONS FOR UP TO 7 USERS" | $408,765 | 2023-10→2026-03 | $165,523/yr → **$23,646/user** |
| DoD — workstation subscription | $427,560 | 2024-09→2027-08 | $142,748/yr (seats unknown) |
| DHS — data feed + terminal | $108,000 | 2023-09→2025-08 | **$54,037/yr** |
| Exec. Office of the President — "SUBSCRIPTION" | $24,000 | 2024-09→2025-09 | **$24,000/yr** |
| EOP — prior year, identical | $24,000 | 2023-09→2024-09 | **$24,000/yr → 0% uplift** |

**Method validated on Bloomberg**: Commerce $212,640/8 seats = $26,580 = $2,215×12 exactly;
Treasury $106,520/4 = $26,630. Both resolve to Bloomberg's published multi-terminal rate; Arjun's
$31,980 = $2,665×12. Government paid Bloomberg's standard card with no bespoke discount → treating
FactSet federal awards as roughly commercially comparable is reasonable (still INFERRED).

## SEC filings (VERIFIED)
FY2025 10-K (FY ended 2025-08-31): ASV $2,405.6M, 8,996 clients, 237,324 users, ASV retention >95%,
client retention 91%. Q3 FY2026 (2026-05-31): ASV $2,484.3M, >9,100 clients, >247,000 users.
- ASV/user: FY2024 $10,423 → FY2025 $10,136 → Q3 FY2026 $10,058.
- ⚠️ **DO NOT read ~$10k as a seat price.** Numerator includes CUSIP Global Services, enterprise
  feeds and API-only revenue with no seat; denominator includes many cheap wealth/limited licences.
  It fell 3.5% while FactSet was RAISING prices = mix shift, not deflation. (Corrects the looser
  read in research_pa_vs_port.md.)
- ✅ Useful: 10-K says client count "includes clients with ASV of $10,000 and above" → **sub-$10k
  configurations demonstrably exist.** FactSet does business at small scale.
- ASV per CLIENT FY2025: $267,408.

## Module structure (REPORTED via Vendr, structure only)
Typically INCLUDED with workstation: fundamentals, estimates, ownership.
Typically SEPARATE: real-time market data, alt/ESG, private-company, fixed-income analytics,
regional content, and — critically — "advanced portfolio analytics, risk models, factor analysis,
quantitative screening." Exchange fees passed through ("thousands per user annually").
→ PA and risk models WILL be separate line items. No per-module dollar figure found anywhere.

## Negotiability & timing (VERIFIED unless noted)
- **Fiscal year ends Aug 31**; Q4 = June-August. Federal contract starts cluster on **Sept 1**
  (SEC, DoD, DHS all run to Aug 31) — FactSet writes paper to its own fiscal calendar.
  → **Optimal negotiation window: May-July, for a Sept 1 start.**
- **Renewals are lengthening**: Q3 FY2026 release — "enterprise renewals extended in length by 30%
  on average." Term length is what they want; trade it for price + a capped escalator.
- FY2025 10-K attributes ASV growth partly to "price increases to existing clients" — no % given.
  Vendr claims 3-5%/CPI escalators (REPORTED). EOP's two identical $24,000 years is VERIFIED
  counter-evidence that 0% renewals happen.
- Discounting described as real and "highly negotiable," discounts common for multi-year terms and
  for buyers showing "active evaluation of alternatives" (REPORTED, unquantified).
- Competitive-displacement incentives / free parallel runs / migration support: **NO evidence
  either way.** Don't assume; do ask.

## ⚠️ SOURCE WARNING: Vendr is unreliable
Its Bloomberg page reports a median contract of $1,108/yr across 31 deals — cannot be terminals.
Its FactSet median $25,160 (range $4,200-$28,179) is therefore a blend of small/partial deals, NOT
a seat price. Its LSEG page is internally inconsistent by an order of magnitude. Pages appear
substantially AI-generated. Used here for STRUCTURAL claims only. Do not quote to a rep.

## Negotiating position
Anchor at **$23,646/user/yr** (Treasury premium workstations) and note it was a 7-seat award, then
ask what one seat costs. Cite the $10,000 client threshold as proof small configs exist. Time the
close for July-August with a Sept 1 start. Trade term length for price and a capped escalator ≤3%.
**Get PA, risk, economics, and API/feed itemised IN WRITING before signing — that is where a
sub-Bloomberg quote becomes a super-Bloomberg invoice.**
