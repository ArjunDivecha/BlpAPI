# PORT replacement research (deep-researcher agent, 2026-08-27)

BOTTOM LINE: no single product replaces PORT at individual price point. Best = two-part stack:
IBKR PortfolioAnalyst (free baseline; attribution IBKR-sleeve-only; external accts via Fiserv OAuth
aggregate for performance but NOT attribution) + local Python for Brinson attribution and factor
risk (35-name book: data problem not code problem — Schwab Trader API + IBKR Flex positions,
iShares daily constituent CSVs for benchmark weights, Fama-French factors; QuantStats/ffn/
Riskfolio-Lib maintained; NONE ships Brinson — ~50 lines pandas; empyrical unmaintained;
OpenBB portfolio attribution died with Terminal v3).

- LSEG Workspace Portfolio Analytics: real attribution capability (sector/security relative return,
  MSCI RiskMetrics + Barra named), but entitlement/pricing unresolved; Workspace ~$22k/yr full,
  ~$3.6k stripped (secondary sources) — lateral move unless stripped tier carries PA. UNRESOLVED.
- YCharts: only commercial Brinson found (~$4,800/yr, advisor-channel custodian feeds; individual
  eligibility unverified). No factor risk.
- Koyfin/Sharesight/Portfolio123/Snowball/Kubera: fail attribution or factor risk. Addepar overkill ($50-70k).
- Honest gap vs PORT: no open Barra-style ex-ante covariance model; substitute = FF5+momentum
  returns-based regressions + Ledoit-Wolf covariance — adequate for TE and tilts, weaker for
  ex-ante decomposition/stress.

RECOMMENDATION: (1) build local Python stack (positions pipeline already exists from PRTU workflow);
(2) turn on IBKR PortfolioAnalyst now; (3) YCharts only if turnkey GUI matters; (4) skip the rest;
Workspace only if sales confirms PA in a sub-$5k tier.
