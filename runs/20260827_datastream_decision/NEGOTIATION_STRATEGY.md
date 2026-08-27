# Bloomberg Negotiation — Ammunition & Strategy (supplement)

**Date:** 2026-08-27 · **For:** Arjun Divecha
**Builds on:** `/Users/arjundivecha/Downloads/bloomberg-personal-subscription-negotiation-briefing.md` (2026-08-03)
**Companion to:** `DECISION_REPORT.md` (same directory)

**Read the Aug 3 briefing first — it is right, and this document does not replace it.** That
briefing correctly establishes the structure: you are converting a corporate seat to a personal
subscription, Bloomberg sells one product at one price, realistic price relief is 0–10%, and the
wins are continuity + a written use-case blessing + a scoped Data License quote.

**What this adds:** hard measured numbers from your own request ledger (which nobody had on
Aug 3), the completed 30-category migration study as leverage, quantified value for a price lock,
and one vulnerability the earlier briefing doesn't mention.

---

## Corrections to my own first draft — read these

I drafted a version of this document before reading the Aug 3 briefing. Two of its
recommendations were wrong and one was actively dangerous:

1. **❌ "Ask for documented/raised API entitlements."** The Aug 3 briefing is correct and I was
   wrong: Bloomberg will not publish, disclose, or formally raise the monthly limit. Ask **once**
   to get your use case on the record, then drop it. Pushing burns capital and marks you as a
   heavy extractor. *Now verified:* Columbia University Libraries (updated June 2026) states
   Bloomberg "no longer extends data limits" and the Help Desk "will **NOT** increase the data
   limit" — documented for educational accounts, with no commercial counter-example found.
   Bloomberg's documented answer to "more data" is a different product (Data License), not a
   bigger entitlement — so pair the question with a DL quote request.
2. **🚨 "Ask for server / scheduled-job use rights."** **Do not do this.** Raising servers,
   VMs, headless execution, or "automation" reroutes you from a $32k retention conversation into
   enterprise licensing and puts compliance attention on your account. The Aug 3 briefing's
   do-not-raise list is right. Your Parallels setup stays out of the conversation entirely.
3. **⚠️ The utilization statistics below are not an argument for more API quota.** There is no
   mechanism to trade unused functionality for quota. Use them for price justification and for
   scoping a Data License quote — not as a "give me more" lever.

---

## New ammunition: your measured consumption

Computed today from `logs/master_bloomberg_log.csv` (2026-08-13 → 08-27, 15 days, 85,941 hits)
and `logs/touched_securities_2026-08.json`. Nobody had these numbers on Aug 3.

| Metric | Measured |
|---|---|
| **Unique securities touched, partial month** | **1,817** |
| Real data consumption (ex-monitoring) | 2,373 hits/day = **0.47%** of the 500k daily cap |
| All-in incl. keepalive pings | 5,729 hits/day = **1.15%** of cap |
| Busiest single day | 12,552 hits = **2.51%** of cap |
| Interactive Terminal functions used | **1** (PORT) |

**Why the 1,817 matters more than the rest.** The Aug 3 briefing identifies the correct mechanic:
the monthly limit is modeled on **unique securities**, and a security consumed once doesn't count
again — so your binding constraint is *universe breadth*, not query frequency. You now have that
number measured. Against the informally-reported 4,000–5,000/month guidance, **you are running at
roughly 35–45% of the line in a half-month** — comfortable, but not so comfortable that a
universe expansion (the 11,011-name Russell 3000 work in Global Data Mart, the 45k-CUSIP 13F
master) wouldn't blow straight through it.

**Two concrete uses:**
- **Scope the Data License Per Security quote precisely.** The Aug 3 briefing says a scoped DL
  quote is the one concrete deliverable a rep can produce. You can now scope it honestly: ~1,800
  securities/month steady-state, daily EOD pricing, monthly/quarterly fundamentals, no intraday,
  no real-time, single consumer, no redistribution.
- **Justify price relief without asking for quota.** "I use one interactive function and half a
  percent of the daily entitlement" is a fair, factual basis for asking what they can do on price.

---

## New ammunition: the completed migration study

Since Aug 3 you have a **30-category, code-level assessment** of replacing Bloomberg with LSEG
Datastream, covering every pipeline you run. This is materially stronger than "I'm considering
alternatives" and it is *true*, which is what makes it usable.

**What you can say, accurately:** the data layer is largely replicable — macro, sovereign yields,
swaps, FX spot/forwards/NDFs, sovereign CDS, futures with selectable roll conventions, Worldscope
fundamentals, survivorship-free equity history, even per-security US short interest all map to
Datastream.

**What you don't volunteer:** that roughly ten categories fail or degrade, and that PORT has no
equivalent anywhere near this price point.

**The strongest competing quote is FactSet, not LSEG.** The Aug 3 briefing already says get a
competing bid and names FactSet as credible. The study sharpens *why*: Datastream replaces
neither your derivative tail nor PORT, whereas FactSet pairs a serious data API **with portfolio
analytics** — making it the only realistic single-vendor replacement for both halves of what you
use. Get the FactSet quote. It is the more honest threat and therefore the better anchor.

---

## ⚠️ The contract trap — verified from Bloomberg's own agreement text

A public-records filing (City of Oceanside, March 2013) contains Bloomberg's standard form
agreement. I fetched it and **verified these clauses directly in the source text** — saved at
`source_bloomberg_terminal_contract_oceanside_2013.txt` in this directory.

> "The Schedule Term shall be **automatically renewed for successive two-year periods** unless SR
> or SP elects not to renew by giving **not less than 60 days' prior written notice** to the
> other. If this Schedule is so renewed ... the charges payable ... for such renewal period shall
> be **calculated at the prevailing rates then offered**."

Three consequences, in order of importance:

1. **Miss the 60-day window and you are committed to another two years** at whatever rate is then
   live — roughly **$64k+ of exposure from one missed calendar reminder.** Diarize the notice date
   at renewal-minus-90 and send written non-renewal notice *regardless of intent*: it costs
   nothing and converts an automatic rollover into a negotiation.
2. **Renewal defaults to prevailing rates** — the January increase rides in automatically unless
   you amend it. This is precisely why a rate lock is the strongest ask: it is a real,
   contract-visible amendment, not a courtesy.
3. **Notice does not avoid charges.** Early termination requires ≥60 days' notice *"and upon
   payment of the charges set forth in paragraph 3."* There is no cheap exit mid-term.

Also verified in the same document:
- **Multi-terminal snap-back:** the lower rate is a shared-network/multi-terminal construct, and
  "at such time as ... multiple terminals are no longer leased, the fee ... shall be increased to
  the prevailing rate for ... a single terminal basis." So the $3,660 (11.4%) gap between the
  single and multi rate has **no documented path on one seat.** Ask, expect no.
- **Circuits and routers are *not* rate-guaranteed** and are terminable by you on 90 days' notice;
  leased hardware on 30. For a single quant seat these are the genuinely removable dollars —
  check your invoice for anything you don't need.
- **Bloomberg Anywhere is billed on the same line as the terminal**, and **BQuant Desktop is
  included with Anywhere**. Don't let either be sold to you as an upgrade — and note BQuant
  Desktop is your BQL channel, so confirm it carries over.
- A formal **Trial License instrument exists**, which makes an extended evaluation a plausible
  (if undocumented) ask.

⚠️ **Scope caveat:** this is a 2013 municipal form. The structure is corroborated elsewhere, but
your personal-subscription agreement may differ in specifics. It tells you what to *look for* in
your own contract — it does not substitute for reading it.

---

## New ammunition: quantify the price lock

The Aug 3 briefing correctly flags term length as a legitimate probe but doesn't price it.
Bloomberg's pattern: **+9.6% Jan 2023, +6.5% Jan 2025**, on a ~2-year cadence tied to weighted
global inflation — so the **next increase lands ~Jan 2027**, inside the term you're about to sign.

Assuming +6.5% in Jan 2027 and Jan 2029, from a $31,980 base:

| Deal | Total paid | vs. unlocked | Saving |
|---|---|---|---|
| 2 years locked @ $31,980 *(standard term)* | $63,960 | $66,039 | **$2,079** (3.1%) |
| 3 years locked @ $31,980 | $95,940 | $100,097 | **$4,157** (4.2%) |
| 4 years locked @ $31,980 | $127,920 | $136,370 | **$8,450** (6.2%) |

Since 2 years is Bloomberg's standard term, the baseline ask is the 2-year lock ($2,079); the
3–4 year versions are the upside probe — *"what does a longer commitment buy me?"*

**Timing matters and favours you right now.** Bloomberg announces increases by letter ahead of the
January effective date — the Jan 2025 rise was announced 9 Oct 2024. Research found **no Jan 2027
announcement issued as of today**, which means you are negotiating *before* the letter lands.
Locking today's rate now is locking ahead of a known-likely increase; locking after the
announcement is a much harder conversation. Do not let this drift past October.

This is a 4–6% effective discount that Bloomberg can grant **without discounting** — no list-price
concession, no precedent set. That is exactly why it's more winnable than a headline cut, and it
stacks with the 0–10% the Aug 3 briefing says is achievable. Offer the long commitment; ask for
today's rate held across it.

---

## The vulnerability the Aug 3 briefing doesn't mention: PORT

You use exactly one interactive Terminal function, and the migration study found **no replacement
for it at any sane price**. LSEG Workspace's portfolio analytics is entitlement-opaque and
probably Bloomberg-priced; the only commercial Brinson tool found was YCharts at ~$4,800/yr with
advisor-channel data feeds; the credible path is building it yourself in Python.

**Therefore: keep PORT out of the conversation as a must-have.** If it comes up, stay neutral —
*"I use PORT for performance analytics; I'm evaluating alternatives for that too."* Both clauses
are true. If Bloomberg learns PORT is the thing that can't be replaced, every other ask you make
gets weaker.

Separately, and regardless of the negotiation: **build the local Brinson + factor-attribution
stack anyway** (see `research_port_replacement.md`). You already have the positions pipeline from
the PRTU workflow. Until that exists, your PORT dependency is real leverage *against* you, and
the cheapest way to strengthen next year's negotiation is to make it not matter.

---

## Two things to nail down before the first call

**1. Your actual numbers.** There is no Bloomberg invoice, contract, or executed agreement
anywhere on disk — I searched Dropbox/AAA Backup, Documents, Desktop, and Downloads. The only
figures available are the $31,980 list-price research and a Family Office budget line
(`Dropbox/FamilyOffice/Finance/Divecha Family Office Operating Expenses.xlsx`, "Data/Bloomberg",
$32,500–$50,000 range). **Get your real current rate, contract end date, and notice window from
email or the Terminal's own account/billing screen before negotiating.** Walking in without your
own contract terms is the one avoidable unforced error.

**2. Your walk-away number, written down first.** Realistic all-in LSEG replacement is ~$20k+ and
still fails ~10 categories and doesn't do PORT — so the premium you're paying for Bloomberg is
roughly $7k–17k/yr, and it buys real things. Decide *now* what outcome makes you actually
migrate. Without a reservation price you'll accept whatever is offered.

---

## The consolidated ask list

Sequenced. Items 1–5 come straight from the Aug 3 briefing and remain the core; 6–7 are the
additions from this work.

1. **Price and terms** for a long-time institutional user converting to a personal seat —
   mention the competing quote here.
2. **UUID continuity** — defaults, monitors, CDE custom fields, saved EQS screens, Lab projects.
3. **Bloomberg Lab for Desktop** — included? What are its BQL download limits?
4. **Written confirmation** that programmatic Desktop API/BQL use for systematic management of
   your own capital is permitted. *(Highest long-term value, costs the rep nothing.)*
5. **Data License Per Security quote** — now scopeable at ~1,800 securities/month, daily EOD
   pricing + monthly fundamentals, single consumer, no redistribution.
6. **Multi-year price lock at today's rate** — worth $2,079 on the standard 2-year term, $4,157
   (3yr) or $8,450 (4yr) if they'll extend.
7. **Migration/gap accommodation** — a credit or timing accommodation if there's a lapse between
   corporate termination and personal start.
8. **Strip the ancillaries** — circuits, routers, leased hardware are separately priced, not
   rate-guaranteed, and terminable by you on 90/30 days' notice. Audit the invoice line by line.
9. **Multi-terminal rate on a single seat** ($3,660/yr, 11.4%) — low odds given the verified
   snap-back clause, but it's the largest single prize on the table, so ask once.
10. **A trial or extended evaluation** before committing — a formal Trial License instrument
    exists, which makes this a real thing to request rather than a favour.

**Confirm, don't pay extra for:** Bloomberg Anywhere (billed on the same line as the terminal) and
BQuant Desktop (included with Anywhere — and it's your BQL channel, so verify it carries across
to the personal subscription).

**Ask once, then drop:** any increase to the monthly DAPI limit.
**Never raise:** servers, VMs, cloud, headless execution, "automation", multiple machines,
redistribution, or caching described as limit circumvention.

---

## Conduct rules

- **Never invent a competing offer.** Cite only quotes you actually hold. The vendor community is
  small, reps compare notes, and a fabricated number destroys the credibility your real study
  earns you.
- **Don't quote the internet's pricing numbers.** Vendr, costbench, godeldiscount and similar
  pages assert volume tiers, "2-year terms unlock 3–5%", setup fees and termination percentages
  that are uncorroborated by any primary source and contradict Bloomberg's verified increase
  history. Citing them marks you as unserious. The only figures worth using are the verified rate
  card ($31,980 / $28,320), the contract clauses above, and your own measured usage. The Data
  License and B-PIPE dollar ranges circulating online are likewise unsourced — treat them as
  unknown until a rep quotes you in writing.
- **Don't threaten to cancel unless you will.** Bloomberg calls bluffs routinely.
- **Make an ask, then stop talking.** Don't negotiate against yourself.
- **Get entitlements and the price lock into the contract**, not an email. Reps rotate territories;
  their assurances don't survive them.
- **Escalate if the answer is a flat no** — first-line reps have narrow authority; retention desks
  have more.
- **Diarize the next notice window immediately** after signing, with a 30-day buffer.
