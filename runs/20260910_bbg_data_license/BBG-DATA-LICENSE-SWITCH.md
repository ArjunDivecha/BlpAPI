# Switching from the Bloomberg Terminal seat to a Bloomberg data subscription — cost and feasibility

**Date:** 2026-09-10 · **For:** Arjun Divecha
**Question:** *"Bloomberg also has a data subscription — what would it cost for me to switch to that?"*

**Method:** scoping search, then a 6-stream deep-research pass (DL, DL+, Per-Security/DLWS, commercial
terms, coverage, procurement anchors) with an adversarial verifier per stream, plus a procurement-anchor
hunt for actual dollars paid. **Two agents failed on an API balance error (`402 Insufficient Balance`):
the core `Data License` research stream and the automatic synthesis agent.** The synthesis below was
done by hand from the surviving raw results, and the DL-product gap is flagged where it matters.

**Companion:** [FACTSET-REPLACEMENT-VERDICT.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/OpusBloomberg/runs/20260910_factset_replacement/FACTSET-REPLACEMENT-VERDICT.md) — the FactSet comparison that prompted this question.

---

## Bottom line

**There is no price, because Bloomberg doesn't publish one — and no single person or one-seat firm is on
record anywhere in the public record buying these products.** Every route is "Request a Demo" / "Contact
sales." This is a quote-and-negotiate exercise, not a priced switch.

But the question turns out to have a more interesting answer than the price:

**The monthly unique-securities cap that has stopped your pulls three times is a *Terminal-entitlement
artefact*, not a law of the data.** The cap is, mechanically, a dollar budget priced on Bloomberg's
Data-License schema (a proprietary weighted model over unique securities × data category). Enterprise
products don't hard-block — they **meter and bill**. That is the only reason this conversation is worth
having: it is the one route that plausibly lifts the constraint that is actually hurting you.

**The catch, and it is a real one:** the cap-lift is a *practitioner claim plus inference*, not
documented anywhere by Bloomberg. Nothing in the public record states that Data License has no
unique-securities limit. It must be confirmed in writing before you rely on it.

**And the product that most sounds like "a data subscription" — DL+ — is the wrong one.** It is a managed
cloud layer *on top of* Data License, not a content entitlement. Buying DL+ alone delivers nothing.

---

## What the options actually are

| Product | What it is | Right for you? |
|---|---|---|
| **Terminal seat** — $31,980/yr | Desktop + BLPAPI, bundles everything. The incumbent. | You have this |
| **Data License (DL) — Bulk** | Content-set subscriptions; whole-universe / dataset delivery (SFTP, REST, cloud) | **Yes** — this is the natural home for your survivorship-free OHLCV, PIT index panels, 34-country macro matrix |
| **Data License — Per Security (PCF)** | Pay-per-use, billed by **instruments × data categories**. Batch/async via SFTP request-file or REST/HAPI. **No Terminal install needed** | **Yes** — for the targeted, named pulls |
| **DLWS / HAPI / BQL web services** | REST interfaces onto the same content | Maybe — BQL survives, but on a negotiated Enterprise tier |
| **DL+** | Managed cloud data-management layer that hosts and links your *existing* DL content into a unified model, publishing to Snowflake/Databricks/Redshift/GCP | **No** — it is a layer *on top of* DL. Cost = DL content + DL+ layer + cloud platform + implementation. A multiple of your seat |
| **B-PIPE / SAPI** | Real-time streaming feeds | **No** — you need historical, not streaming. SAPI's fixed charge also includes a unique-securities component, so it is not an escape |

Two structural differences from BLPAPI that matter:

- **It is batch/async, not interactive.** SFTP request-file or triggered jobs. Fine for a nightly Python
  pipeline; not a drop-in for request/response lookups.
- **It separates from the Terminal entirely** — which means losing the desktop, Bloomberg News, and IB chat,
  none of which you appear to use programmatically but all of which you currently pay for.

---

## The cap question — answered honestly

**Do not treat this as settled.** What the evidence supports, and what it doesn't:

**Supported.** The Terminal's cap is a proprietary weighted model over unique securities × data category,
not a published number. Third-party guidance puts it at ~4,000–5,000/mo; Bloomberg HelpDesk guidance in
2014 was 5,000–7,000 with a dollar budget. It is a Terminal/Desktop-API construct that the Help Desk will
not raise. Data License splits into Bulk (content-set subscriptions) and Per Security (metered by
instruments and fields), and is quoted per workload, not per user.

**Claimed but not documented.** That pay-per-use licences convert the hard block into a bill rather than
enforcing a ceiling. The practitioner testimony is direct — *"Bloomberg will not block you for retrieving
more data… you will be charged later for it"* — and it is consistent with the metering model. But **no
Bloomberg document says the monthly unique-securities cap is lifted under Data License.** The verifier
explicitly downgraded this from "evidenced" to "practitioner claim + inference." It is the single thing a
quote must confirm in writing.

**Worth knowing.** Bloomberg sales representatives reportedly steer Terminal users who repeatedly hit the
cap toward a pay-per-use licence. That is precisely your situation, which is useful leverage.

---

## What it costs

**Bloomberg publishes no price.** The only real per-user fee schedule found in Bloomberg's own material is
for BDRSL post-trade APA data ($20/month per end user, view-only) — real, but a different product entirely
and not a Data License price. Every Data License or B-PIPE dollar figure circulating on the open web
(GodelGuide, CostBench, Vendr, Multiples.vc) is unsourced and mutually inconsistent.

### Procurement anchors — actual dollars paid

| Buyer | Scope | Annualised | Note |
|---|---|---|---|
| Treasury OFR, DOE/EIA (multiple) | Narrow-scope Data License ("Request Builder") | **~$9,000–$28,000/yr** | ⚠️ **2011–2019 legacy-product awards**, not a current price floor |
| Dept of State | Data-only enterprise subscription renewal | **$798,000** (one year) | The only unambiguously data-only contract found |
| US Commerce | "Data subscription" | **~$608,000/yr** | Agency scale |
| Bank of England | Managed data services (Bloomberg Polarlake / DL+) | **~£187,000/yr**, 4-yr term | The DL+-shaped deal |
| UK Cabinet Office | User licences **and** data licence together | **~£324,000/yr** | Bundled, not data-only |

**Single-user / very-small-firm band: roughly $10,000–$30,000/yr for narrow-scope Data License** —
MEDIUM confidence, inferred from the federal anchors, and *inferred by analogy only*. **No public record
anywhere shows a single person or one-seat firm buying Data License, DL+, or B-PIPE.** Broad-scope
coverage of your category breadth (macro panel + index + fundamentals + estimates + credit) would be
materially more, and the agency-scale anchors above show where that ends up.

**Against your $31,980:** a narrow-scope quote could plausibly come in *below* it; a broad-scope quote
covering everything you actually pull will not. Either way the number is unknown until you ask.

---

## Coverage delta

**Carries over off-Terminal** (same mnemonics, Bloomberg's own marketing claims alignment with Terminal
content — vendor claim, not independently verified): PIT fundamentals with vintages, consensus/BEST
estimates, ECFC-style economic-release consensus (the *PiT Economic Releases & Surveys* dataset), **FX vol
surfaces**, corporate events and pricing history, and short interest via a third-party feed (S3 Partners)
on DL.

**Needs an extra licence on top of base DL:** index-level content — which is exactly where **credit index
OAS (`LF98OAS`/`LUACOAS`)**, index total returns, and probably **PIT Russell 1000/3000 membership** (a
third-party FTSE Russell product) sit.

**Not evidenced / likely gaps:** the hedge-fund universe with returns, and exchange foreign-flow series.
**Sovereign CDS history is unverified** and complicated by the finding that consensus CDS is not a
Bloomberg product.

**Lost outright:** IB chat (no API), real-time streaming (needs B-PIPE/SAPI), news (separate licence).
BQL survives only on a negotiated Enterprise tier; PORT survives only as PORT Enterprise.

**Net:** for your *structured* data the enterprise side is close to a like-for-like substitute — closer
than FactSet was, which is the point. For the *interactive/analytics* layer it is clearly worse.

---

## The risk nobody advertises

Bloomberg's general Terms of Service **prohibit constructing or storing a database from the Service.**
Your entire operation is a local database constructed from Bloomberg data — PIT panels, 11,011-name
survivorship-free OHLCV, vintage fundamentals.

Whether a Data License agreement permits retained local storage of PIT and delisted history for
own-capital research, and whether machine-learning training on it is covered, is **not answerable from any
public source.** The Data License contract is negotiated and private. This is the first question for a
sales conversation, and it decides more than the price does.

Also note: Bloomberg's January 2025 ~6.5% increase applied to **data licenses and B-PIPE as well as
Terminals** — this is not a price-stable corner of the market.

---

## What I'd do

**Get the quote, and make it a single-item quote.** Ask specifically for:

1. **Data License — Per Security (PCF)**, metered on instruments × data categories, for your actual
   workload (~4,500 uniques/mo, your named field list).
2. **Data License — Bulk** for the whole-universe pulls (survivorship-free OHLCV, PIT index panels,
   34-country macro matrix) — priced separately, because Bulk may escape per-security metering in a way
   named requests do not.
3. **In writing, three things the public record cannot tell you:**
   - Does the monthly unique-securities cap apply at all under Data License? (the crux)
   - Does the agreement permit retained local storage and ML training for own-capital research?
   - Are index-level feeds (credit OAS, index TR) and FTSE Russell constituents included, or separately
     licensed?

**Skip DL+ entirely** — it is a management layer, and you have no cloud data platform to manage.

**The honest framing:** you are not shopping for a cheaper Bloomberg. You are testing whether the cap that
has stopped you three times is purchasable headroom. If the quote comes back and the cap is confirmed
lifted, the right comparison is not "$X vs $31,980" — it is "$X vs $31,980 **plus** the free-source
relocations that buy back an eighth of your cap for nothing." Do those first regardless
([EARLY-WARNING-and-WSH.md](file:///Users/arjundivecha/Dropbox/AAA%20Backup/A%20Working/Bloomberg%20Leak%20Audit/remediation/EARLY-WARNING-and-WSH.md)).
If they clear enough headroom, this whole question may stop mattering.

---

## Confidence

**HIGH** — the product structure (DL vs DL+ vs Per Security vs B-PIPE; DL+ being a layer, not a content
entitlement; batch/async delivery; the Terminal-only items). Multiple independent sources, including
Bloomberg's own product pages and integrator documentation.

**HIGH** — that Bloomberg publishes no price and that no single-seat buyer exists in the public record.
This is confirmable negatively and was confirmed by exhaustive search.

**MEDIUM** — the $10k–$30k narrow-scope band. Inferred from 2011–2019 legacy federal awards; the verifiers
flagged these as not necessarily a current price floor.

**LOW — and it is the one that matters** — whether Data License actually lifts the monthly unique-securities
cap. Practitioner claim plus metering-model inference. **Unknown, not established. Do not act on it without
written confirmation.**

**Not researched:** the core `Data License` bulk-product stream failed on the API balance error, so the
Bulk pricing and content-set structure is the thinnest part of this document. If you want that closed,
re-running the workflow after topping up the account would fill it — the script is saved and resumes from
cache.
