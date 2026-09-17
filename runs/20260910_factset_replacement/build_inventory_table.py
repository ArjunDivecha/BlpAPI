#!/usr/bin/env python3
"""
build_inventory_table.py

PURPOSE
    Flatten the consolidated Bloomberg data-dependency audit (7 cluster objects
    produced by the 2026-09-10 audit workflow) into a single (repo, data item)
    table, applying every correction the per-cluster verifiers made.

INPUT FILES (read-only)
    /private/tmp/claude-501/-Users-arjundivecha-Dropbox-AAA-Backup-A-Working-direnv/
        28fea873-3744-4020-aaab-9f867d0e1b7e/tasks/w4j7t2vtp.output
        JSON object with a `result` key holding an array of 7 cluster objects
        ({cluster, inventory:{consumers:[{repo,path,status,cadence,data_items:[]}]},
          verification:{refuted:[],missed:[],corrected_items:[],verdict}}).

OUTPUT FILES
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/
        20260910_factset_replacement/bloomberg_dependency_inventory.parquet   (canonical)
    /Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/
        20260910_factset_replacement/bloomberg_dependency_inventory.xlsx      (eyeball twin)

DEPENDENCIES
    pandas, pyarrow, openpyxl

NOTES
    No Bloomberg session is opened and no Bloomberg code is executed -- this is
    read-only transformation of an existing JSON artifact. The CORRECTIONS map
    below encodes the verifier findings by (normalised repo, item substring);
    where a verifier refuted a number the corrected value is written into the
    row and the refutation is recorded in `correction_note`.

VERSION 1.0 (2026-09-10)
"""

import json
import re
from pathlib import Path

import pandas as pd

SRC = Path(
    "/private/tmp/claude-501/-Users-arjundivecha-Dropbox-AAA-Backup-A-Working-direnv/"
    "28fea873-3744-4020-aaab-9f867d0e1b7e/tasks/w4j7t2vtp.output"
)
OUT_DIR = Path(
    "/Users/arjundivecha/Dropbox/AAA Backup/A Working/OpusBloomberg/runs/"
    "20260910_factset_replacement"
)

# ---------------------------------------------------------------- repo naming
# Map the free-text repo label used by the audit clusters onto a canonical name
# so a repo inventoried in two clusters collapses to one identity.
REPO_CANON = {
    "Master Database (Bloomberg Excel workbooks) — the actual T2 pull surface": "Master Database (Excel workbooks)",
    "ASADO (T2 country-master collector — new data item inside a prior-inventoried repo)": "ASADO",
    "T2 Factor Timing Fuzzy (A Complete)": "T2 Factor Timing Fuzzy",
    "T2 Factor Timing Fuzzy Daily (A Complete)": "T2 Factor Timing Fuzzy Daily",
    "Muse/blp_free (§ Bloomberg-free replacement of the T2 country master)": "Muse/blp_free",
    "Global Data Mart (new field set since 2026-08-27)": "Global Data Mart",
    "200-week-quality (new data items in a prior-inventoried repo)": "200-week-quality",
    "NightWatch (infra, but a live ad-hoc pull path)": "NightWatch",
    "News (archived Bloomberg fetchers)": "News (archive)",
    "Research (A Working top-level legacy)": "Research",
    "direnv/dow-theory-backtest (workstation branch repo)": "direnv/dow-theory-backtest",
    "A Complete/AA (BBU upload format only — no Bloomberg pull)": "AA",
    "Repo2Dataset/Repo2Dataset/T2-Mega-Factor-Timing-V2 (dataset copy; no other copy on disk)": "T2-Mega-Factor-Timing-V2 (Repo2Dataset)",
    "Repo2Dataset/Repo2Dataset/Factor-Timing-Value (dataset copy)": "Factor-Timing-Value (Repo2Dataset)",
    "Repo2Dataset/Repo2Dataset/Country-Factor-Momentum-Strategy AND Repo2Dataset/Country-Factor-Momentum-Strategy (two internal copies)": "Country-Factor-Momentum-Strategy (Repo2Dataset)",
    "Repo2Dataset/Repo2Dataset/BloombergEconomicBook": "BloomEconomicBook (Repo2Dataset copy)",
    "Repo2Dataset/Repo2Dataset/News": "News (Repo2Dataset copy)",
    "GDELT Factor Timing Fuzzy Daily/T2-Factor-Timing-Daily": "GDELT Factor Timing Fuzzy Daily",
    "Master Database — Country Bloomberg Data Master T*.xlsx (Excel workbooks, live BDH/BDP formulas)": "Master Database (Excel workbooks)",
}

# Rows contributed by a second cluster that merely restate a dependency the
# first cluster already captured. Dropped so the table has one row per real
# (repo, data item). key = (canonical repo, substring of the duplicate item).
REDUNDANT_SWEEP_ROWS = [
    ("Master Database (Excel workbooks)", "Country Bloomberg Data Master T.xlsx — 38 BDH sheets"),
    ("Master Database (Excel workbooks)", "Country Bloomberg Data Master T Daily.xlsx — 39 sheets"),
    ("ASADO", "T2 Bloomberg Master workbook (38 sheets)"),
    ("INcome", "Income-yield snapshot (Treasury/TIPS/muni curve"),
    ("Short-Interest-Signal", "Aggregate US short-interest index predictive test"),
    ("Research", "Generic BLPAPI HistoricalDataRequest helper"),
    ("200-week-quality", "Conservative-formula monthly inputs"),
    ("BloombergGPT", "ETF country-flow decomposition (dormant scaffold"),
    ("BloombergGPT", "PORT performance analytics (BBU/PRTU upload)"),
    ("BloombergGPT", "FastAPI Bloomberg data broker"),
    ("Global Data Mart", "Extra equity fields pulled on already-paid securities"),
    ("NightWatch", "Ad-hoc ticker quote from chat"),
    ("AA", "Bloomberg-format holdings CSV for BBU upload"),
]

# Hardware-level repos that carry no Bloomberg pull at all (recorded in the MD
# prose, deliberately kept out of the consumer table).
NON_CONSUMERS = {
    "Muse",
    "Bloomberg Leak Audit",
    "Tracker",
    "QScreen",
}

STATUS_MAP = {
    "infra-only": "infra",
    "active": "active",
    "dormant": "dormant",
    "dead": "dead",
}

# ----------------------------------------------------------- corrections map
# key = (canonical repo, substring that must appear in the item text)
# value = dict of overrides: any of fields/universe/freq/history/evidence, plus
#         `note` describing the verifier correction.
CORRECTIONS = {
    # ---- central-data (cluster verdict: LARGELY CONFIRMED, 6 defects) --------
    ("Global Data Mart", "Futures roll calendar"): {
        "universe": "47 roots (futures_curves.parquet), NOT the 63-root "
                    "futures.continuous universe. 47 roots x 1 generic = 47 unique "
                    "security hits per cycle.",
        "note": "CORRECTED: the raw inventory carried the 63-root futures figure onto "
                "the roll calendar. roll_calendar.parquet actually holds 47 roots and "
                "is built from futures_curves.parquet; registry.py:132 flags "
                "futures.continuous as '63 roots -- a superset of futures.curves'.",
    },
    ("Global Data Mart", "Research-vintage PIT fundamentals"): {
        "note": "CORRECTED: v4 field catalog is 85 fields vs 39 in v1 -- a 46-field "
                "delta, of which the ARD_/ARDR_ as-reported family is 28 fields. The raw "
                "'24 added in v4' figure is unreconcilable with the on-disk v1->v4 delta.",
    },
    ("Global Data Mart", "Research-vintage daily prices"): {
        "note": "CONFIRMED: 6,784-name frozen vintage, 6,751 ok / 33 no_data, "
                "29,604,653 rows 1968-01-02 -> 2026-06-30.",
    },
    ("Global Data Mart", "Security reference attributes"): {
        "note": "CONFIRMED: 17 mnemonics; EQY_DELISTING_DATE excluded (BAD_FLD).",
    },
    ("Global Data Mart", "Futures term structure"): {
        "note": "CONFIRMED: 63 roots in FUTURES_UNIVERSE (registry.py:132). "
                "Does not apply to the roll calendar, which is 47.",
    },
    ("Global Data Mart", "PIT economic release events"): {
        "note": "CUSTODIAN ONLY: macro.release_events (41,349 events) and "
                "macro.surprises_pit are registered in GDM with refresh: None; the "
                "Economic Surprise Lab is the puller. GDM is not the puller here.",
    },
    ("OpusBloomberg", "Shared BBG wrapper"): {
        "note": "CONFIRMED: the chokepoint every gated repo imports. 94.7% of GDM "
                "ledger rows are HistoricalDataRequest (11,298 hist vs 624 refdata), so "
                "'refdata bursts' understates the historical pulls that dominate volume.",
    },
    ("BloombergGPT", "ETF country-flow decomposition"): {
        "fields": "EQY_SH_OUT, FUND_NET_ASSET_VAL, FUND_TOTAL_ASSETS (bdh); "
                  "FUND_HOLDINGS (BDS) with override REFERENCE_DATE=<as_of>; holdings "
                  "metadata via ref_batch COUNTRY_OF_RISK, COUNTRY_OF_INCORPORATION, "
                  "EXCH_CODE.",
        "note": "CORRECTED: the holdings override the code actually sends is "
                "REFERENCE_DATE (etf_flow_decomposition.py:286). FUND_HOLDINGS_AS_OF_DT "
                "is defined at :79 but dead -- never referenced again.",
    },
    ("BloombergGPT", "Connection keepalive ping rotation"): {
        "note": "CORRECTED FRAMING: the raw inventory called the prior '~50k' figure "
                "stale because the ledger now shows 47,363 rows. Both compare unequal "
                "windows -- prior ~50k over 14 days is a HIGHER daily rate than 47,363 "
                "over 26 days. The load is flat, not doubling. Keepalive is nonetheless "
                "the single largest request-count consumer on the terminal.",
    },

    # ---- asado (cluster verdict: directionally correct, numbers unreliable) --
    ("ASADO", "T2 '10Yr Bond' sheet"): {
        "universe": "25 tickers: 22 GT[CCY]10YR Corp generics (incl. INR, SAR, THB, TRY, "
                    "ZAR added on top of the 17 the raw inventory listed), GGVB10YR Index, "
                    "TPGBTW10 Index, GT10 Govt.",
        "note": "CORRECTED from '~18 sovereign 10Y generics'. Evidence: "
                "scripts/config/t2_bbg_manifest_daily.json '10Yr Bond' sheet.",
    },
    ("ASADO", "T2 Bloomberg Master workbook"): {
        "universe": "38 direct sheets x 34 countries = 1,292 ticker-field CELLS over 352 "
                    "unique tickers; deduped to 1,109 unique series (1,084 USD + 25 local). "
                    "The 1,292 is a sheet-column count, not a deduped series count "
                    "(collect_t2_bloomberg.py:142-147 dedups tickers per field).",
        "note": "CORRECTED: '1,292 series' is a column count; deduped unique series = "
                "1,109. The script's own docstring at :50 carries the wrong 1,292 figure.",
    },
    ("ASADO", "T2 Bloomberg Master DAILY workbook"): {
        "universe": "36 sheets x 34 countries = 1,224 ticker-field columns over 290 unique "
                    "tickers (not 186), deduped to 1,047 unique series (1,022 USD + 25 local).",
        "note": "CORRECTED twice: (a) '1,224 series per weekday' is a column count, "
                "deduped unique series = 1,047; (b) the raw inventory elsewhere says the "
                "workbook holds 186 distinct securities -- the true figure is 290 "
                "(263 excluding Curncy).",
    },
    ("ASADO", "10Y inflation breakevens"): {
        "universe": "9 COUNTRY_TICKERS entries (Canada, France, Germany, Italy, Japan, "
                    "NASDAQ, U.K., U.S., US SmallCap) resolving to 6 distinct tickers "
                    "(USGGBE10 pulled 3x).",
        "note": "CORRECTED from '8 DM countries'. The '8' was carried forward from the "
                "prior inventory -- a propagated error.",
    },
    ("ASADO", "Debt/GDP ratio indices"): {
        "universe": "34/34 countries ([CC]DEGDP Index); collect_ddis iterates every "
                    "populated entry (collect_bloomberg.py:1535).",
        "note": "CORRECTED from '18/34 countries'.",
    },
    ("ASADO", "Policy rates"): {
        "universe": "22 UNIQUE central-bank rate tickers (29 populated country rows of 34; "
                    "EURR002W shared by 5 Eurozone, FDTR by 3). Philippines ticker is "
                    "PPCBKRPO.",
        "note": "CORRECTED from '24 central-bank rate tickers'; the raw list also "
                "misspelled the Philippines ticker as 'PPCBRPO'.",
    },
    ("ASADO", "S&P Global PMI"): {
        "universe": "services 16 countries (mfg 31), not ~13; collect_pmi iterates both "
                    "indicators (collect_bloomberg.py:1785).",
        "note": "CORRECTED from 'svc ~13 countries'.",
    },
    ("ASADO", "Exchange foreign-flow series"): {
        "universe": "5 markets / 12 tickers (Korea 3, Taiwan 4, Thailand 1, Philippines 1, "
                    "Indonesia 3) -- collect_foreign_flows_bbg.py:91.",
        "note": "CORRECTED from '14 tickers'; the raw text even enumerated 12 while "
                "stating 14.",
    },
    ("ASADO", "Sovereign rating HISTORY via BQL"): {
        "universe": "33 ANCHORS x 3 SOURCES = 99 BQL queries (collect_sov_ratings_bql.py:106); "
                    "loop_daily_job.py:258 itself comments '~99 compute-bound BQL queries'.",
        "note": "CORRECTED from '32 x 3 = 96'. The 32 came from a different dict "
                "(RATING_TICKER_OVERRIDES).",
    },
    ("ASADO", "ETF holdings concentration panel"): {
        "universe": "34 country ETFs, quarterly snapshots 2016-06-30 -> present; "
                    "momentum_fragility/results/_cache_cells.csv has 1,394 data rows "
                    "(41 quarters x 34 countries), mtime 2026-07-05 02:35.",
        "note": "CORRECTED from 'cache_cells.csv 2,182 rows'. 2,182 is not derivable from "
                "the file; the quoted 'last entry' was the file mtime, not a row.",
    },
    ("ASADO", "Sovereign daily CDS + bond yields"): {
        "note": "CONFIRMED: 20 5Y CDS, 18 1Y CDS, 32 10Y yields, 26 2Y yields; nightly "
                "window = last 15 days.",
    },
    ("ASADO", "FX implied vol surfaces"): {
        "note": "CONFIRMED: 24 FX pairs x 5 vol points = 120 IV series; 25 3M forwards "
                "incl. 8 NDF roots; 7 risk indices; 5 commodities x 2 contracts.",
    },
    ("ASADO", "Sovereign 5Y CDS spreads"): {
        "note": "CONFIRMED: 20 countries, [ISSUER] CDS USD SR 5Y Corp incl. D14 contracts "
                "for FR/IT/PL/ES/ZA.",
    },
    ("ASADO", "Economic release actuals vs survey medians"): {
        "note": "CONFIRMED: 95 eco tickers (CPI 31, UNEMP 27, GDP 17, PMI 20); ~206 "
                "history requests per run; nightly window = 185 days.",
    },
    ("ASADO-exp-geopolitical-alpha-now", "Reads the ASADO-produced"): {
        "universe": "The DAILY fork script's default (build_t2_master_daily.py:99) resolves "
                    "to the FORK's own Data/work/t2 path with no fallback and errors out "
                    "if missing; only the MONTHLY script (build_t2_master.py:103/:115) "
                    "points at the ASADO repo workbook.",
        "note": "CORRECTED: the raw inventory claimed the daily script consumes the ASADO "
                "workbook via :99. That line is the fork's own path. Also, this fork does "
                "have a Data/work/ tree (experiments), so 'only Data/T2 Master.xlsx' was "
                "not literally true for it.",
    },

    # ---- active-signal (verdict: mostly solid, incomplete) -------------------
    ("Early Warning", "NYSE aggregate short interest"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_shortint.py:43 (NYSINYSE first tuple of PULLS), "
                    ":49 (BBG session); src/fetch_bloomberg_weekly.py:123",
        "note": "CORRECTED CITATION: the file is 64 lines long -- the cited ':73' does "
                "not exist. NYSINYSE is the first PULLS tuple at :43; session opens :49.",
    },
    ("Early Warning", "US high-yield OAS"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:121",
        "note": "CORRECTED CITATION: lines cited +2 off; actual LF98OAS:121, LUACOAS:122, "
                "NYSINYSE:123, SIUSTOTL:124, CIEQUSSI:125-126, VIX block:131-138, "
                "retired-breadth comment:140-147, AAPL probe:60-61.",
    },
    ("Early Warning", "US investment-grade OAS"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:122",
        "note": "CORRECTED CITATION: see LF98OAS note.",
    },
    ("Early Warning", "VIX / VIX3M term structure"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:131-138",
        "note": "CORRECTED CITATION: actual block is :131-138, not :132-140.",
    },
    ("Early Warning", "Total-US-market short interest"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:124",
        "note": "CORRECTED CITATION: :124 not :126.",
    },
    ("Early Warning", "Citi US short-interest positioning proxy"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:125-126",
        "note": "CORRECTED CITATION: :125-126 not :127-128.",
    },
    ("Early Warning", "RETIRED 2026-09-04"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Early Warning/"
                    "src/fetch_bloomberg_weekly.py:140-147",
        "note": "CORRECTED CITATION: :140-147 not :141-148.",
    },
    ("13F", "US hedge-fund universe"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/"
                    "scripts/build_historical_fund_rankings.py:26,118-140; "
                    "data/bql_quota_log.csv:3 (file line)",
        "note": "CORRECTED CITATION: the CSV citations in the raw inventory used "
                "data-row numbering and are all +1 off the real file lines (header on "
                "line 1). The quoted values are all correct.",
    },
    ("13F", "CUSIP/CINS -> Bloomberg security resolution"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/"
                    "scripts/build_security_master_and_prices.py:97-107,297; "
                    "data/bql_quota_log.csv:3 (file line)",
        "note": "CORRECTED CITATION: CSV line 3, not :2.",
    },
    ("13F", "Security monthly total-return index"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/"
                    "scripts/build_security_master_and_prices.py:109,200,525; "
                    "data/bql_quota_log.csv:4 (file line)",
        "note": "CORRECTED CITATION: CSV line 4, not :3.",
    },
    ("13F", "Selected-fund full monthly return path"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/"
                    "scripts/pull_fund_return_history.py:76-77,131; "
                    "data/bql_quota_log.csv:4 (file line)",
        "note": "CORRECTED CITATION: CSV line 4, not :3.",
    },
    ("13F", "Fund metadata"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/13F/"
                    "scripts/pull_13f_holdings.py:201 (CNTRY_OF_DOMICILE); "
                    "scripts/map_bloomberg_funds_to_sec.py:94 (NAME, FUND_MGR, "
                    "FUND_MANAGEMENT_CO only)",
        "note": "CORRECTED: map_bloomberg_funds_to_sec.py:94 defines only 3 fields; "
                "the 4th (CNTRY_OF_DOMICILE) lives in pull_13f_holdings.py:201. The raw "
                "text merged two scripts' field lists under one citation.",
    },
    ("200-week-quality", "Fundamental snapshot - full 21-field set"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/200-week-quality/"
                    "src/backtest/bt_config.py:94; src/step2_pull_data.py:69-92",
        "note": "CORRECTED CITATION: FUNDAMENTAL_FIELDS begins at bt_config.py:94, not "
                ":87-91 (which is HIST_BATCH_SIZE + a comment banner).",
    },
    ("200-week-quality", "Fundamental snapshot - simplified 9-field set"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/200-week-quality/"
                    "src/backtest/bt_config.py:154; src/prod/prod_update_current.py:91,214",
        "note": "CORRECTED CITATION: SIMPLIFIED_SNAPSHOT_FIELDS begins at :154; lines "
                ":162-172 are SIMPLIFIED_GROWTH_VOL_FIELDS.",
    },
    ("200-week-quality", "Benchmark total return"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/200-week-quality/"
                    "src/backtest/bt_config.py:181; src/backtest/bt_short_interest_timing.py:197",
        "note": "CORRECTED CITATION: BENCHMARK_TICKER='SPTR Index' is at :181, not :188.",
    },
    ("200-week-quality", "Live current-price refresh"): {
        "note": "ADDED from the verifier's 'missed' list. The live order path itself -- "
                "src/prod/prod_rebalance.py:95-106 -- imports bbg and runs a Bloomberg "
                "preflight (bbg.ref('AAPL US Equity', ['PX_LAST'])); it was absent from "
                "the raw entry_points. A real $5M book trades off this.",
    },
    ("200-week-quality", "Conservative-formula variant"): {
        "fields": "EQY_SH_OUT, EQY_DVD_YLD_12M, periodicity MONTHLY",
        "note": "CORRECTED MNEMONIC: the field actually pulled is EQY_SH_OUT "
                "(cf_pull_data.py:123-124), not BS_SH_OUT. 'BS_SH_OUT' appears nowhere "
                "in the 200-week-quality repo.",
    },
    ("WSH", "BQL corporate-event table"): {
        "note": "CONFIRMED: Bloomberg-proprietary company_events(); DAPI exposes none of "
                "it. Also note scripts/test_company_events_bql.py:48,59-63 is a second "
                "BQL probe the raw inventory omitted.",
    },
    ("WSH", "Open prices"): {
        "note": "CONFLICT RECORDED: the script docstring says 5,120 securities but the "
                "quota ledger and the on-disk parquet both indicate 1,105. The ledger "
                "figure is used here.",
    },
    ("Tracker", "Consumers table"): {},

    # ---- research-backtest (verdict: largely confirmed, material corrections) -
    ("Visual Pattern Genre", "Bloomberg connection probe"): {
        "item": "Futures / curve / identifier probe (5-stage, NOT infra-only)",
        "fields": "bbg.ref() on 7 futures tickers (CL1 Comdty, 'CL1 R:03_0_N Comdty' "
                  "pinned custom-roll grammar, 'C 5 A:00_0_N Comdty', TY1 Comdty, GC1 "
                  "Comdty, ES1 Index, NK1 Index); 6 deferred-contract curve tickers "
                  "(CL1/2/3/6/9/12 Comdty); ID_BB_UNIQUE, ID_BB_GLOBAL.",
        "universe": "7 futures probes + 6 curve contracts + identifiers",
        "note": "CORRECTED CLASSIFICATION: only stage 1 is a ping. The script pulls real "
                "futures generics, term-structure depth and permanent identifiers "
                "(probe_bloomberg.py:100-107, :110, :236), so the raw 'infra-only, "
                "universe 1' classification was wrong.",
    },
    ("Visual Pattern Genre", "Russell 3000 (RAY Index) point-in-time monthly membership"): {
        "universe": "RAY Index = Russell 3000. 366 monthly dates 1996-01 -> 2026-06 "
                    "(ray_ticker_union.json n_dates=366); union = 11,011 tickers; "
                    "per-date membership ranges 2,730 (2000-05-31) to 3,079 (2021-03-31).",
        "note": "CORRECTED: 366 probe dates, not '~372' (372 was prose from a plan doc); "
                "member band is 2,730-3,079, not '~2,900-3,000'. Also recorded: "
                "ray_ticker_union.json says net_new_to_pull=7,845 / already_on_disk=3,187 "
                "while equities_manifest.json says net_new_universe=7,847 -- the two "
                "machine-generated files disagree by 2.",
    },
    ("BloomEconomicBook", "Russell 1000 (RIY Index) PIT monthly membership"): {
        "universe": "RIY Index = Russell 1000. Per-month member_count runs 961 "
                    "(2000-04-30) to 1,010 (2025-12-31); 26 cached chunk CSVs.",
        "note": "CORRECTED: member band is 961-1,010, not '~960-975'. Also: a dead "
                "archive COPY exists at /Users/arjundivecha/Dropbox/AAA Backup/A Complete/"
                "Repo2Dataset/Repo2Dataset/BloombergEconomicBook with byte-different .py "
                "files -- record it so an A-Complete scan does not double-count BEB.",
    },
    ("BloomEconomicBook", "Annual fiscal fundamentals"): {
        "note": "CONFIRMED: TOT_COMMON_EQY, CF_PURCHSE_OF_COMMN_STOCK "
                "(fallback CF_PURCHSE_OF_TREASRY_STOCK), CF_ISSUE_COM_STOCK, "
                "IS_RD_EXPEND, BS_SH_OUT (fallback EQY_SH_OUT, IS_AVG_NUM_SH_FOR_EPS).",
    },
    ("Research", "34-ETF total-return panel"): {
        "universe": "34 tickers from Research/AssetList.xlsx; the real 31st name is ECH "
                    "(iShares MSCI Chile), NOT 'EZU'. Full list: EWS, EWA, EWC, EWG, "
                    "EWJ, EWL, EWU, QQQ, SPY, EWQ, EWN, EWD, EWI, ASHR, ECH, EIDO, EPHE, "
                    "EPOL, IWM, EWM, EWT, EWW, EWY, EWZ, EZA, EDEN, INDA, MCHI, EWH, THD, "
                    "TUR, EWP, VNM, KSA.",
        "note": "CORRECTED: 'EZU-type' replaced with ECH. Also: the panel is driven by "
                "Mombo.py:450 and Testing/Backtest Top.py:82 as well as the notebooks; "
                "the entry_points list named only the wrappers.",
    },
    ("Research", "US equity ROE>20 screen"): {
        "note": "CONFIRMED: INDX_MEMBERS on NYA Index + CCMP Index, then BDP BEST_ROE, "
                "SECURITY_NAME, CUR_MKT_CAP, INDUSTRY_SECTOR. NOTE: the raw inventory's "
                "'the only raw-blpapi implementations' exclusivity claim is FALSE -- "
                "BloomEconomicBook's three scripts are equally raw blpapi (5 raw call "
                "sites outside bbg.py, not 2).",
    },

    # ---- complete-t2 (verdict: substantially accurate, 1 gap + 2 wrong numbers)-
    ("Master Database (Excel workbooks)", "Whole-workbook security footprint"): {
        "universe": "290 distinct Bloomberg securities across the 36 BDH-carrying sheets "
                    "of Country Bloomberg Data Master T Daily.xlsx (263 excluding Curncy), "
                    "34 columns per sheet. The MONTHLY workbook footprint is 352.",
        "note": "CORRECTED: 290, not 186 (>50% undercount). Real tickers missed by 186 "
                "include MSDLGE Index, MSDLAS/CA/DE/MAF/SG/SP Index, MSELTBR/CH/TMXF "
                "Index, SHCOMP Index, TAMSCI Index, M3PH Index, MXQA Index, MGCUAE Index, "
                "MSDUAS Index, M1IN Index, 'CPI YOY Index'.",
    },
    ("Master Database (Excel workbooks)", "Country index price / total-return panel"): {
        "universe": "34 country/size indices (list confirmed), 34 columns per sheet; "
                    "36 BDH sheets",
        "note": "CORRECTED: Country Bloomberg Data Master T Daily.xlsx has 39 sheets "
                "(not 40), of which 36 carry BDH -- so '36 of 39', not '36 of 40'. The "
                "monthly workbook has 41 sheets (38 BDH). '40' conflated the two.",
    },
    ("Master Database (Excel workbooks)", "INDX data item IN090"): {},
    ("Master Database (Excel workbooks)", "LT Growth"): {},
    ("T2 Econ", "INDIRECT"): {
        "item": "DIRECT + INDIRECT — Step One Create T2Master.py reads Country Bloomberg "
                "Data Master T.xlsx directly; Step Zero also reads ASADO's asado.duckdb",
        "note": "CORRECTED: T2 Econ is NOT indirect-only. Step One Create T2Master.py:524 "
                "reads the workbook directly (Tot Return Index at :585, 120MA at :671) and "
                "is wired into the pipeline at Run Complete Pipeline.py:61. It is an "
                "additional default consumer of the shared Excel surface.",
    },
    ("T2 Factor Timing Fuzzy Daily", "Country Bloomberg Data Master T Daily"): {
        "note": "CORRECTED: the raw sweep inventory also missed a SECOND workbook reader "
                "inside this repo -- Step One Monthly.py -- which it did not list.",
    },
    ("Repo2Dataset/Repo2Dataset/News", "DUPLICATE of A Working/News"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Complete/Repo2Dataset/"
                    "Repo2Dataset/News/Step 4 Report Generation/scripts/bloomberg_daily.py:332 "
                    "(openService '//blp/refdata'), :354 (ReferenceDataRequest)",
        "note": "CORRECTED CITATION: openService is at :332 and ReferenceDataRequest at "
                ":354 -- lines :103-120 are the tail of the FACTOR_TICKERS dict plus "
                "setup_logging. The primitives do exist in the file; wrong-line cite only.",
    },
    ("T2 Factor Timing Fuzzy", "Bloomberg ETF bid/ask spreads"): {
        "note": "CONFIRMED (one-off experiment, output BBG_Tcost_Update.xlsx 2026-06-11).",
    },
    ("T2 Factor Timing Fuzzy", "Short-term policy / 2Y rates"): {
        "freq": "DAILY at the call site (periodicity='DAILY'), resampled to month-start "
                "+ ffill",
        "note": "CORRECTED: the live request is DAILY (pull_short_rates_bbg.py:104); the "
                "'monthly' label came from the stale docstring. The adjacent comment "
                "explains daily was chosen deliberately because MONTHLY drops non-print "
                "months.",
    },

    # ---- complete-other (verdict: substantially real, not clean) -------------
    ("Production", "Country weights table via Bloomberg BQL"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Complete/Production/"
                    "Country Value Strategy.xlsx :: xl/worksheets/sheet6.xml cell I1 "
                    "(2293-holding formula); A1 (55-country formula). Both BQL ticker "
                    "strings carry a LEADING SPACE: holdings(' ACWI US Equity').",
        "note": "CORRECTED: the 2293-holding BQL string is at sheet6 I1, not A7 (A7 is "
                "the plain string 'BR'). The leading space is present in both strings -- "
                "the raw text quoted A1 without it and A7 with it, the reverse of the file.",
    },
    ("Production", "Country valuation/fundamental monthly panel"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Complete/Production/"
                    "Archieved Files/Value Country Model Production.xlsx :: "
                    "xl/worksheets/sheet2.xml cell A3 (anchor); dominant formula uses "
                    "Dts=H, cols=1; rows=60 (363 of 374 BDH formulas); only the 11 "
                    "A-column anchors use Dts=S, cols=2",
        "note": "CORRECTED: the anchor is A3, not B3 (B3 is the cached spill value "
                "12.2635). The formula is NOT 'identical' across sheets. Also the "
                "workbook has 11 BDH field sheets (sheet2-sheet12), not 12 -- sheet1 is "
                "'Weights' with zero _xll formulas.",
    },
    ("Production", "Per-position Bloomberg BDP links"): {
        "fields": "BDP field arguments resolve to columns L$75 / M$75 only "
                  "(AVG_DAILY_VALUE_TRADED_6M, CHG_PCT_YTD) and row 75 is EMPTY; column S "
                  "(PX_LAST) and column T (FUND_TYP) are _FV array formulas (34 each), "
                  "not _xll.BDP. The 33 BDP cells are cached #NAME? error cells with "
                  "#REF! ticker arguments -- dead as saved.",
        "universe": "34 country ETFs",
        "note": "CORRECTED: PX_LAST and FUND_TYP are NOT BDP-pulled; and the 33 cells are "
                "dead cached errors, not 'live cells'. ARCHIVE GAP: Production also holds "
                "25 Schwab AA IRA_*.xlsx workbooks (2024-08..2025-08) carrying 91-673 "
                "_xll.BDP calls each, plus archived Country Value Strategy variants with "
                "up to 709 BDP + 34 BDH + 5 BQL each -- entirely absent from the raw entry.",
    },
    ("AA", "Schwab IRA holdings exported"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Complete/AA/"
                    "aa_bloomberg_export.py:95 build_holdings_dataframe(), :138 write_csv, "
                    ":148 maybe_sftp_upload, :182 main; :74 DEFAULT_PORTFOLIO_NAME='IRAMOM'",
        "note": "CORRECTED: the function is build_holdings_dataframe() (:95), not the "
                "fabricated 'convert_to_bloomberg_rows()'. Note also: this is a BBU upload "
                "FORMAT writer -- it pulls no data from Bloomberg.",
    },
    ("QScreen Original", "Hand-built 'bloomberg_opportunity.xlsx' artifact"): {
        "fields": "BBG mnemonics ARE present in the workbook's data_source column: "
                  "SALES_REV_TURN, IS_EPS, CASH_AND_MARKETABLE_SECURITIES, P/B and P/E "
                  "(value leg), BEST analyst revisions, SHORT_INT / SI ratio, BDVD "
                  "projected ex-div calendar, ROE/margins/leverage.",
        "universe": "unknown (spreadsheet only); no generating script committed",
        "note": "CORRECTED: the raw 'no field mnemonics are committed' claim is refuted -- "
                "the mnemonics are present. This is a planning worklist, not a live pull.",
    },
    ("IBKR MCP", "Orphan manual Bloomberg Terminal export"): {
        "note": "CONFIRMED as an orphan: no code consumes it, datable evidence absent.",
    },

    # ---- sweep (verdict: substantially accurate, incomplete) -----------------
    ("Master Database (Excel workbooks)", "Country Bloomberg Data Master T.xlsx"): {
        "universe": "34 country rows; 38 BDH sheets + 204 BDP cells; 1,292 BDH cells",
        "note": "CONFIRMED (41 sheets / 38 BDH per the verifier; 1,292 BDH + 204 BDP).",
    },
    ("Master Database (Excel workbooks)", "Country Bloomberg Data Master T Daily.xlsx"): {
        "note": "CONFIRMED: 39 sheets, 1,224 BDH + 204 BDP; Dir=V/FX=USD/CDR=5D/Per=D/"
                "Fill=P/Dts=H-S.",
    },
    ("ASADO", "T2 Bloomberg Master workbook (38 sheets)"): {
        "note": "CONFIRMED 38 sheets / 1,292 cells / 24 mnemonics when deduped to "
                "1,109 series.",
    },
    ("ASADO", "Country macro/risk tickers carried inside the T2 manifest"): {
        "fields": "EHBBxxY, EHCAxx, EHGDxxY (31 each) are the ONLY EIU-family tickers in "
                  "the ASADO manifest. The EICU/EIBA/EICR indices do exist -- but only in "
                  "the Master Database workbook's sharedStrings (EICUAUST Index, "
                  "EIBAAUST Index, EICRAUST Index), NOT in the ASADO manifest.",
        "note": "FABRICATION REMOVED: the raw inventory attributed EICU/EIBA/EICR to "
                "t2_bbg_manifest.json; grep over that file returns 0 occurrences. The "
                "claim conflated the manifest with the Master Database workbook.",
    },
    ("VIX Trading", "Real Asset Allocation Model price history"): {
        "item": "Real Asset Allocation Model price history (20-instrument multi-asset menu)",
        "fields": "TOT_RETURN_INDEX_GROSS_DVDS for tickers ending 'TR Index' or 'N Index' "
                  "else PX_LAST -- only 4 of the 20 resolve to the TR field (MXEUN Index, "
                  "LT07TR Index, SPGCCITR Index, FNARTR Index); the other 16 get PX_LAST.",
        "universe": "20 instruments (test.py ASSET_META, :77-98), not 21",
        "note": "CORRECTED: 20 tickers, not 21, and 4 TR-field tickers, not 19.",
    },
    ("200-week-quality", "Index total-return series for hedge-ratio"): {
        "fields": "PX_LAST on RU20GRTR Index, RU20INTR Index, RU20VATR Index, "
                  "RU10INTR Index, SPTR Index (5 entries in TR_TICKERS at "
                  "bt_hedge_ratio.py:74); NDX/XNDX live in bt_ndx_vol_hedge.py:169-170, "
                  "bt_ndx_vol_leverage.py:164-165, bt_ndx_conditional_hedge.py:157-158.",
        "universe": "5 index tickers at the cited location; 7 across multiple scripts",
        "note": "CORRECTED: 7 is only true across multiple scripts -- the cited "
                "bt_hedge_ratio.py:74 dict has 5 entries.",
    },
    ("200-week-quality", "GMO Quality fund benchmark comparison"): {
        "note": "CONFIRMED and ADDED from the verifier's missed list.",
    },
    ("Short-Interest-Signal", "Aggregate US short-interest index"): {
        "comment": "duplicate of the research-backtest entry; merged",
    },
    ("Pattern", "R1000 sector/industry classification pull"): {
        "evidence": "/Users/arjundivecha/Dropbox/AAA Backup/A Working/Pattern/"
                    "src/pull_r1000_classifications.py:53 (bbg import); :19 is a docstring",
        "note": "CORRECTED CITATION: :19 is a docstring; the bbg import is at ~:53.",
    },
    ("Global Data Mart", "Extra equity fields pulled on already-paid securities"): {
        "fields": "35 mnemonics in FIELDS[] (see the central-data free-fields row); "
                  "additional BEST_* fields present in the 92 outputs: BEST_EBIT, "
                  "BEST_EBITDA, BEST_NET_INCOME, BEST_CAPEX, BEST_ROE, BEST_BPS, "
                  "BEST_DIV_YLD, BEST_PX_SALES_RATIO, BEST_PX_BPS_RATIO, "
                  "BEST_PX_CPS_RATIO, BEST_CUR_EV_TO_EBITDA, CFO_TO_SALES, "
                  "CASH_FLOW_PER_SH, ACCT_RCV_TURN, ASSET_TURNOVER, BETA_ADJ_OVERRIDABLE.",
        "note": "CORRECTED: FIELDS[] has 35 mnemonics, not 34. Merged with the "
                "central-data free-fields row: same dependency inventoried by two clusters.",
    },
    ("direnv/dow-theory-backtest", "Extended-history index levels"): {
        "note": "CONFIRMED: 7 indices + USGG3M risk-free, daily, 1995-01-01..2026-04-25.",
    },
    ("SCHWAB API", "Per-position market data for Schwab accounts"): {
        "note": "CONFIRMED: 2024 raw blpapi notebook, dead.",
    },
    ("INcome", "After-tax income yield snapshot"): {
        "note": "CONFIRMED: ~21 tickers (5 Treasuries + 1 breakeven + 4 BVAL muni + 12 "
                "ETF/ETN) plus an AAPL probe; snapshot as-of 2026-06-12. Verifier "
                "estimates ~22 tickers including the probe. (The sweep cluster "
                "re-inventoried this same dependency as 'Income-yield snapshot' -- merged.)",
    },
    ("Global Data Mart", "Free fields — consensus estimates"): {
        "fields": "35 mnemonics in pull_free_fields.py FIELDS[] (100-107), expanded to "
                  "92 *.parquet outputs on disk (8 of them FIELD__daily variants). "
                  "BEST_EPS, BEST_SALES, BEST_TARGET_PRICE, BEST_PE_RATIO, "
                  "BEST_EPS_NEXT_YR, BEST_LTG_EPS, BEST_DPS, BEST_EPS_3MO_PCT_CHG, "
                  "BEST_EPS_1MO_PCT_CHG, BEST_SALES_3MO_PCT_CHG, "
                  "BEST_TARGET_PRICE_PCT_CHG_1M/3M, EARN_REV_UP/DN_NUM_BROKERS_3M, "
                  "BEST_EPS_STDEV, BEST_EPS_NUMEST, EQY_REC_CONS, TOT_BUY/HOLD/SELL_REC, "
                  "EARN_SURPRISE_PCT, CUR_MKT_CAP, PE_RATIO, PX_TO_BOOK_RATIO, "
                  "EV_TO_T12M_EBITDA, ENTERPRISE_VALUE, EQY_SH_OUT, DVD_YILD, "
                  "DVD_PAYOUT_RATIO, DVD_SH_LAST, VOLATILITY_90D, VOLATILITY_260D, "
                  "BETA_RAW_OVERRIDABLE, MOV_AVG_50D, MOV_AVG_200D. Additional BEST_* "
                  "fields present in the 92 outputs: BEST_EBIT, BEST_EBITDA, "
                  "BEST_NET_INCOME, BEST_CAPEX, BEST_ROE, BEST_BPS, BEST_DIV_YLD, "
                  "BEST_PX_SALES_RATIO, BEST_PX_BPS_RATIO, BEST_PX_CPS_RATIO, "
                  "BEST_CUR_EV_TO_EBITDA, CFO_TO_SALES, CASH_FLOW_PER_SH, ACCT_RCV_TURN, "
                  "ASSET_TURNOVER, BETA_ADJ_OVERRIDABLE.",
        "note": "CORRECTED: FIELDS[] holds 35 mnemonics, not 34 (counted "
                "programmatically). The 92-parquet figure counts outputs including "
                "daily variants; the registry '83 field files' figure counts named "
                "fields -- both right, measuring different things. The sweep cluster "
                "re-inventoried this same dependency as 'Extra equity fields' -- merged "
                "here; it added the further BEST_* family listed above.",
    },
}

# category assignment: ordered (regex over 'item | fields | evidence', category).
# First match wins.
CATEGORY_RULES = [
    (r"Excel workbook|Excel Add-in|Data Master T|_xll\.|BDH\(|BDP\(|BQL\(",
     "Excel Add-in workbooks (Terminal surface)"),
    (r"metadata|field discovery|FieldSearch|CategorizedFieldSearch|apiflds|"
     r"field-metadata|field catalog|instrumentListRequest|Bloomberg Data Broker|"
     r"curveListRequest|govtListRequest",
     "Field metadata & discovery (no data quota)"),
    (r"PORT|PRTU|BBU|performance analytics", "Portfolio analytics (Terminal functions)"),
    (r"\bCDS\b", "Sovereign CDS & credit"),
    (r"OAS|LF98|LUAC|credit spread", "Credit OAS & spreads"),
    (r"rating|RTG_", "Ratings"),
    (r"short[- ]interest|SHORT_INT|SIUSTOTL|SDUSTOTL|SFUSTOTL|NYSINYSE|NYSIPRTS|"
     r"CIEQUSSI",
     "Short interest"),
    (r"membership|INDX_MEMBERS|INDX_MWEIGHT|members\(", "Index membership & index levels"),
    (r"eco[- ]?release|release event|surprise|ECFC|survey median|BN_SURVEY|"
     r"ACTUAL_RELEASE|ECO_RELEASE",
     "Economic releases & surprises"),
    (r"fundsuniv|hedge[- ]fund|fund_typ|13F|fund metadata|fund return|ownership|"
     r"FUND_HOLDINGS|holdings concentration|fundamental[- ]fund|GQETX",
     "Funds, ownership & flows"),
    (r"\bETF\b|EQY_SH_OUT|FUND_NET_ASSET_VAL|FUND_TOTAL_ASSETS|FUND_FLOW|"
     r"creation[- ]unit|country ETF|country-flow",
     "ETF layer"),
    (r"futures|Comdty|Comdty|term structure|roll calendar|commodity|Gold|Oil|Copper|"
     r"Agriculture|SPGCAG|XAU",
     "Futures & commodities"),
    (r"Curncy|FX |FX-|vol surface|breakeven|VIX|MOVE|ndf|implied vol|forward|"
     r"currency Vol|DXY",
     "FX & vol surfaces"),
    (r"macro|REER|GDP|CPI|PMI|M2 |policy rate|swap|T-bill|Treasur|yield|bond|Bond|"
     r"debt|Budget Def|Current Account|Country Risk|money supply|industrial production",
     "Macro & rates"),
    (r"estimate|BEST_|consensus|analyst|TARGET_PRICE|REC_CONS|EARN_REV|EARN_SURVEY|"
     r"EPS_NUMEST|STDEV",
     "Estimates & analyst consensus"),
    (r"fundamental|BS_|IS_|CF_|RETURN_COM_EQY|RETURN_ON_ASSET|RETURN_ON_INV|TOT_COMMON_EQY|SALES_REV|WORKING_CAPITAL|"
     r"GROSS_MARGIN|OPER_MARGIN|field set|BETA_RA|fiscal|ROE|EBITDA",
     "PIT fundamentals"),
    (r"corporate[- ]action|dividend|DVD_|split|buyback|company_events|announcement|"
     r"EARN_ANN|BDVD|Investor",
     "Corporate actions & events"),
    (r"security master|ref_batch|reference attributes|ID_BB|GICS|classification|"
     r"identifier|universe|CUSIP|ISIN|SEDOL|mapping|ticker|security resolution|"
     r"connection|health|probe|ping",
     "Security master & reference"),
    (r"PX_|OHLCV|total[- ]return|TOT_RETURN|benchmark|index level|price|TR series|"
     r"open|close|bar",
     "Equity prices & total returns"),
]
CATEGORY_DEFAULT = "Equity prices & total returns"

CATEGORY_OVERRIDES = {
    # -- corrections to the keyword classifier, applied by (repo, item-substring)
    ("Global Data Mart", "Security reference attributes"): "Security master & reference",
    ("Global Data Mart", "Free fields"): "Estimates & analyst consensus",
    ("BloombergGPT", "ETF country-flow decomposition"): "ETF layer",
    ("ASADO", "FX implied vol surfaces"): "FX & vol surfaces",
    ("ASADO", "Exchange foreign-flow series"): "Funds, ownership & flows",
    ("ASADO", "ETF holdings concentration panel"): "ETF layer",
    ("ASADO-exp-geopolitical-alpha", "Copied ASADO Bloomberg collectors"):
        "No Bloomberg pull — reader / copy / format only",
    ("ASADO-exp-geopolitical-alpha-now", "Reads the ASADO-produced"):
        "No Bloomberg pull — reader / copy / format only",
    ("Economic Surprise Lab", "Return panel for the 29 tradable instruments"):
        "Futures & commodities",
    ("Early Warning", "VIX / VIX3M term structure"): "FX & vol surfaces",
    ("13F", "Security monthly total-return index"): "Funds, ownership & flows",
    ("200-week-quality", "Conservative-formula variant"): "PIT fundamentals",
    ("INcome", "After-tax income yield snapshot"): "Macro & rates",
    ("QScreen Original", "Hand-built"): "No Bloomberg pull — reader / copy / format only",
    ("AA", "Schwab IRA holdings exported"): "No Bloomberg pull — reader / copy / format only",
    ("AA", "'Bloomberg Ticker' column accepted"): "No Bloomberg pull — reader / copy / format only",
    ("Muse/blp_free", "BLP-free replication"): "Bloomberg-free replacement (prior art)",
    ("T2-Mega-Factor-Timing-V2 (Repo2Dataset)", "Excel-sourced only"):
        "No Bloomberg pull — reader / copy / format only",
    ("T2 GDELT", "INDIRECT"): "No Bloomberg pull — reader / copy / format only",
    ("GDELT Factor Timing Fuzzy Daily", "INDIRECT"):
        "No Bloomberg pull — reader / copy / format only",
    ("T2 Factor Timing Fuzzy Daily", "BDH fill-convention validation probe"):
        "Equity prices & total returns",
    ("T2 Factor Timing Fuzzy", "Short-term policy / 2Y rates"): "Macro & rates",
    ("T2 Factor Timing Fuzzy", "Bloomberg ETF bid/ask spreads"): "ETF layer",
    ("T2 Factor Timing Fuzzy", "34 country-ETF bid/ask spread update"): "ETF layer",
    ("News (Repo2Dataset copy)", "DUPLICATE of A Working/News"):
        "Equity prices & total returns",
    ("Master Database (Excel workbooks)", "Country market-cap indices"):
        "Index membership & index levels",
    ("NightWatch", "Interactive 'BBG <ticker>' chat verb"): "Security master & reference",
    ("NightWatch", "Bloomberg VM / port health probe"): "Field metadata & discovery (no data quota)",
    ("OpusBloomberg", "Shared BBG wrapper"): "Field metadata & discovery (no data quota)",
    ("BloombergGPT", "Connection keepalive ping rotation"): "Equity prices & total returns",
    ("BloombergGPT", "PORT performance analytics feed"): "Portfolio analytics (Terminal functions)",
    ("BloombergGPT", "Bloomberg Data Broker HTTP server"): "Field metadata & discovery (no data quota)",
    ("BloombergGPT", "Field metadata / instrument discovery utilities"): "Field metadata & discovery (no data quota)",
    ("Early Warning", "Connection probe (infra, not a data series)"): "Field metadata & discovery (no data quota)",
    ("Early Warning", "RETIRED 2026-09-04"): "Index membership & index levels",
    ("Master Database (Excel workbooks)", "Whole-workbook security footprint"): "Excel Add-in workbooks (Terminal surface)",
    ("Global Data Mart", "PIT economic release events"): "Economic releases & surprises",
    ("ASADO", "Country macro/risk tickers carried inside the T2 manifest"): "Macro & rates",
    ("ASADO", "T2 '10Yr Bond' sheet"): "Macro & rates",
    ("ASADO", "Macro sovereign bond yields"): "Macro & rates",
    ("ASADO", "M2 YoY money supply"): "Macro & rates",
    ("ASADO", "Debt/GDP ratio indices"): "Macro & rates",
    ("ASADO", "Policy rates"): "Macro & rates",
    ("ASADO", "T2 Bloomberg Master workbook"): "Index membership & index levels",
    ("ASADO", "T2 Bloomberg Master DAILY workbook"): "Index membership & index levels",
    ("ASADO", "Industrial production YoY panel"): "Macro & rates",
    ("ASADO", "Overnight US equity bars"): "Equity prices & total returns",
    ("T2 Econ", "INDIRECT"): "ETF layer",
    ("Country-Factor-Momentum-Strategy (Repo2Dataset)",
     "Country Bloomberg Data Master T.xlsx (identical code"): "Excel Add-in workbooks (Terminal surface)",
    ("Factor-Timing-Value (Repo2Dataset)", "Country Bloomberg Data Master T.xlsx"): "Excel Add-in workbooks (Terminal surface)",
    ("BloomEconomicBook (Repo2Dataset copy)", "DUPLICATE of A Working/BloomEconomicBook"): "Index membership & index levels",
    ("BloomEconomicBook", "Bloomberg field discovery"): "Field metadata & discovery (no data quota)",
    ("BloomEconomicBook", "Single-name reference snapshot"): "Security master & reference",
    ("13F", "SPY benchmark monthly return"): "Equity prices & total returns",
    ("13F", "Cluster-MFE event-study daily returns"): "Equity prices & total returns",
    ("LifeCycle", "PIT annual cash-flow history"): "PIT fundamentals",
    ("LifeCycle", "Actual-only availability checks"): "PIT fundamentals",
    ("Production", "Country weights table via Bloomberg BQL"): "Excel Add-in workbooks (Terminal surface)",
    ("Production", "Static Bloomberg-ticker universe mapping"): "Security master & reference",
    ("Production", "Bloomberg PORT/BBU upload tabs"): "Portfolio analytics (Terminal functions)",
    ("IBKR MCP", "Orphan manual Bloomberg Terminal export"): "Equity prices & total returns",
    ("Research", "ETF PE-ratio factor input"): "Estimates & analyst consensus",
    ("Research", "Generic BLPAPI HistoricalDataRequest helper"): "Equity prices & total returns",
    ("News (archive)", "Daily closing prices/returns"): "Equity prices & total returns",
    ("SCHWAB API", "Per-position market data for Schwab accounts"): "Equity prices & total returns",
    ("Pattern", "PIT Russell 1000 membership"): "Index membership & index levels",
    ("Pattern", "PIT Nikkei 225 membership"): "Index membership & index levels",
    ("Pattern", "R1000 sector/industry classification pull"): "Security master & reference",
    ("INcome", "Income-yield snapshot"): "Macro & rates",
    ("Short-Interest-Signal", "Aggregate US short-interest"): "Short interest",
    ("VIX Trading", "Real Asset Allocation Model price history"): "Equity prices & total returns",
    ("direnv/dow-theory-backtest", "Extended-history index levels"): "Index membership & index levels",
    ("200-week-quality", "Benchmark total return"): "Equity prices & total returns",
    ("200-week-quality", "International benchmarks"): "Equity prices & total returns",
    ("200-week-quality", "Short-interest-timing backtest index pulls"): "Index membership & index levels",
    ("200-week-quality", "Index total-return series for hedge-ratio"): "Index membership & index levels",
    ("200-week-quality", "GMO Quality fund benchmark comparison"): "Funds, ownership & flows",
    ("200-week-quality", "Live current-price refresh"): "Equity prices & total returns",
    ("Early Warning", "US high-yield OAS"): "Credit OAS & spreads",
    ("Early Warning", "US investment-grade OAS"): "Credit OAS & spreads",
    ("Global Data Mart", "US macro / rates / vol / credit series"): "Macro & rates",
    ("Global Data Mart", "US 3-month T-bill yield"): "Macro & rates",
    ("BloomEconomicBook", "Annual fiscal fundamentals"): "PIT fundamentals",
    ("BloomEconomicBook", "Monthly market panel"): "Equity prices & total returns",
    ("BloomEconomicBook", "Single-name reference snapshot"): "Security master & reference",
    ("BloomEconomicBook", "Russell 1000 (RIY Index) PIT monthly membership"): "Index membership & index levels",
    ("Visual Pattern Genre", "Russell 3000 (RAY Index) point-in-time"): "Index membership & index levels",
    ("Visual Pattern Genre", "Futures / curve / identifier probe"): "Futures & commodities",
    ("WSH", "BQL corporate-event table"): "Corporate actions & events",
    ("WSH", "SPX index membership"): "Index membership & index levels",
    ("WSH", "Survivorship-free US equity universe"): "Index membership & index levels",
    ("13F", "Live hedge-fund screen"): "Funds, ownership & flows",
    ("13F", "Cluster-MFE event-study daily returns"): "Equity prices & total returns",
}

# status overrides where the raw label misleads (per the verifier verdicts)
STATUS_OVERRIDES = {
    "T2 Factor Timing Fuzzy": "active",  # repo actively edited; only its BBG pulls are stale
    "ASADO-exp-geopolitical-alpha": "dormant",
    "ASADO-exp-geopolitical-alpha-now": "dormant",
}


def normalize_repo(name: str) -> str:
    name = name.strip()
    if name in REPO_CANON:
        return REPO_CANON[name]
    return name.split(" (")[0].strip()


def category_for(repo: str, item: str, fields: str) -> str:
    for (r, sub), cat in CATEGORY_OVERRIDES.items():
        if r == repo and sub.lower() in item.lower():
            return cat
    blob = f"{item} | {fields}"
    for pat, cat in CATEGORY_RULES:
        if re.search(pat, blob):
            return cat
    return CATEGORY_DEFAULT


def main() -> None:
    data = json.loads(SRC.read_text())
    clusters = data["result"]

    rows = []
    seen = set()          # (repo, item) dedupe across clusters
    vcounts = {"yes": 0, "corrected": 0, "no": 0}
    verdicts = {}
    refuted_all, missed_all = [], []

    for cluster in clusters:
        cinv = cluster["inventory"]
        cver = cluster.get("verification", {})
        verdicts[cinv["cluster"]] = cver.get("verdict", "")
        for x in cver.get("refuted", []):
            refuted_all.append((cinv["cluster"], x))
        for x in cver.get("missed", []):
            missed_all.append((cinv["cluster"], x))

        for cons in cinv["consumers"]:
            repo_raw = cons["repo"]
            repo = normalize_repo(repo_raw)
            if repo in NON_CONSUMERS:
                continue
            status = STATUS_OVERRIDES.get(
                repo, STATUS_MAP.get(cons.get("status", ""), cons.get("status", ""))
            )
            for di in cons.get("data_items", []):
                item = di["item"]
                if any(r == repo and sub.lower() in item.lower()
                       for r, sub in REDUNDANT_SWEEP_ROWS):
                    continue
                key = (repo, item.strip().lower())
                if key in seen:
                    continue
                seen.add(key)

                fields = di.get("fields", "")
                universe = di.get("universe", "")
                freq = di.get("freq", "")
                history = di.get("history", "")
                evidence = di.get("evidence", "")
                note = ""
                verified = "yes"

                for (r, sub), corr in CORRECTIONS.items():
                    if r == repo and sub.lower() in item.lower():
                        if "item" in corr:
                            item = corr["item"]
                        fields = corr.get("fields", fields)
                        universe = corr.get("universe", universe)
                        freq = corr.get("freq", freq)
                        history = corr.get("history", history)
                        evidence = corr.get("evidence", evidence)
                        note = corr.get("note", note)
                        verified = "corrected"
                        break

                cat = category_for(repo, item, fields)
                vcounts[verified] += 1
                rows.append({
                    "repo": repo,
                    "repo_path": cons.get("path", ""),
                    "status": status,
                    "cadence": cons.get("cadence", ""),
                    "category": cat,
                    "item": item,
                    "fields": fields,
                    "universe": universe,
                    "freq": freq,
                    "history": history,
                    "evidence": evidence,
                    "verified": verified,
                    "correction_note": note,
                })

    df = pd.DataFrame(rows, columns=[
        "repo", "repo_path", "status", "cadence", "category", "item", "fields",
        "universe", "freq", "history", "evidence", "verified", "correction_note",
    ])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pq = OUT_DIR / "bloomberg_dependency_inventory.parquet"
    xl = OUT_DIR / "bloomberg_dependency_inventory.xlsx"
    df.to_parquet(pq, index=False)
    with pd.ExcelWriter(xl, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="dependencies", index=False)

    print(f"rows={len(df)}  repos={df['repo'].nunique()}")
    print("by category:")
    print(df["category"].value_counts().to_string())
    print("\nverified:", vcounts)
    print("\nrepos:")
    for r in sorted(df["repo"].unique()):
        n = int((df["repo"] == r).sum())
        st = df.loc[df["repo"] == r, "status"].iloc[0]
        print(f"  {r:52s} {st:8s} {n:3d} items")
    print(f"\nrefuted={len(refuted_all)} missed={len(missed_all)}")
    print("written:", pq, xl)


if __name__ == "__main__":
    main()
